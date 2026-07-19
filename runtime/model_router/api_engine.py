"""
runtime/model_router/api_engine.py
Zero-dependency OpenAI-compatible /chat/completions API client.
Adapted from HacxGPT-CLI's api.py — replaces openai/litellm SDKs entirely.
System 26 — Model Intelligence Router: Transport Layer.
"""

from __future__ import annotations

import json
import time
import uuid
import base64
import hashlib
import os
import io
import copy
import mimetypes
import urllib.request
import urllib.error
import urllib.parse
import ssl
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, Iterator, List, Optional, Tuple, Union, Callable


class APIError(Exception):
    def __init__(self, message: str, status_code: int = None, response: Any = None, body: Any = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response = response
        self.body = body

    def __str__(self):
        if self.status_code:
            return f"[{self.status_code}] {self.message}"
        return self.message


class AuthenticationError(APIError): pass
class PermissionDeniedError(APIError): pass
class NotFoundError(APIError): pass
class RateLimitError(APIError): pass
class BadRequestError(APIError): pass
class InternalServerError(APIError): pass
class APIConnectionError(APIError): pass
class APITimeoutError(APIConnectionError): pass


class _BaseModel:
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

    def get(self, key, default=None):
        return getattr(self, key, default)

    def to_dict(self) -> dict:
        result = {}
        for key, value in self.__dict__.items():
            if value is None:
                continue
            if isinstance(value, _BaseModel):
                result[key] = value.to_dict()
            elif isinstance(value, list):
                result[key] = [
                    item.to_dict() if isinstance(item, _BaseModel) else item
                    for item in value
                ]
            else:
                result[key] = value
        return result

    def model_dump(self, exclude_none: bool = True) -> dict:
        d = self.to_dict()
        if exclude_none:
            return {k: v for k, v in d.items() if v is not None}
        return d

    def model_dump_json(self, indent: int = None) -> str:
        return json.dumps(self.model_dump(), indent=indent, default=str)


class FunctionCall(_BaseModel):
    def __init__(self, name: str = None, arguments: str = None, **kwargs):
        super().__init__(**kwargs)
        self.name = name
        self.arguments = arguments


class ToolCall(_BaseModel):
    def __init__(self, id: str = None, type: str = "function", function: FunctionCall = None, **kwargs):
        super().__init__(**kwargs)
        self.id = id or f"call_{uuid.uuid4().hex[:24]}"
        self.type = type
        self.function = function


class ChatMessage(_BaseModel):
    def __init__(self, role: str = None, content: Union[str, list, None] = None, name: str = None,
                 function_call: FunctionCall = None, tool_calls: List[ToolCall] = None,
                 tool_call_id: str = None, refusal: str = None,
                 reasoning_content: str = None, thought: str = None, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        self.name = name
        self.function_call = function_call
        self.tool_calls = tool_calls
        self.tool_call_id = tool_call_id
        self.refusal = refusal
        self.reasoning_content = reasoning_content
        self.thought = thought


class DeltaMessage(_BaseModel):
    def __init__(self, role: str = None, content: str = None, function_call: FunctionCall = None,
                 tool_calls: List[ToolCall] = None, refusal: str = None,
                 reasoning_content: str = None, thought: str = None, **kwargs):
        super().__init__(**kwargs)
        self.role = role
        self.content = content
        self.function_call = function_call
        self.tool_calls = tool_calls
        self.refusal = refusal
        self.reasoning_content = reasoning_content
        self.thought = thought


class Choice(_BaseModel):
    def __init__(self, index: int = 0, message: ChatMessage = None, finish_reason: str = None, **kwargs):
        super().__init__(**kwargs)
        self.index = index
        self.message = message
        self.finish_reason = finish_reason


class StreamChoice(_BaseModel):
    def __init__(self, index: int = 0, delta: DeltaMessage = None, finish_reason: str = None, **kwargs):
        super().__init__(**kwargs)
        self.index = index
        self.delta = delta
        self.finish_reason = finish_reason


class Usage(_BaseModel):
    def __init__(self, prompt_tokens: int = 0, completion_tokens: int = 0, total_tokens: int = 0, **kwargs):
        super().__init__(**kwargs)
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.total_tokens = total_tokens


class ChatCompletion(_BaseModel):
    def __init__(self, id: str = None, object: str = "chat.completion", created: int = None,
                 model: str = None, choices: List[Choice] = None, usage: Usage = None,
                 system_fingerprint: str = None, **kwargs):
        super().__init__(**kwargs)
        self.id = id or f"chatcmpl-{uuid.uuid4().hex[:29]}"
        self.object = object
        self.created = created or int(time.time())
        self.model = model
        self.choices = choices or []
        self.usage = usage
        self.system_fingerprint = system_fingerprint


class ChatCompletionChunk(_BaseModel):
    def __init__(self, id: str = None, object: str = "chat.completion.chunk", created: int = None,
                 model: str = None, choices: List[StreamChoice] = None, usage: Usage = None, **kwargs):
        super().__init__(**kwargs)
        self.id = id or f"chatcmpl-{uuid.uuid4().hex[:29]}"
        self.object = object
        self.created = created or int(time.time())
        self.model = model
        self.choices = choices or []
        self.usage = usage


class Stream:
    def __init__(self, response_iterator: Iterator[ChatCompletionChunk]):
        self._iterator = response_iterator
        self._collected: List[ChatCompletionChunk] = []
        self._consumed = False

    def __iter__(self) -> Iterator[ChatCompletionChunk]:
        return self._stream()

    def __next__(self) -> ChatCompletionChunk:
        return next(self._stream())

    def _stream(self) -> Iterator[ChatCompletionChunk]:
        for chunk in self._iterator:
            self._collected.append(chunk)
            yield chunk
        self._consumed = True

    def close(self):
        if not self._consumed:
            for _ in self._stream():
                pass

    def collect(self) -> ChatCompletion:
        if not self._consumed:
            for _ in self._stream():
                pass
        if not self._collected:
            return ChatCompletion()
        merged_content = {}
        merged_tool_calls = {}
        finish_reasons = {}
        model = None
        cid = None
        created = None
        roles = {}
        for chunk in self._collected:
            if chunk.model: model = chunk.model
            if chunk.id: cid = chunk.id
            if chunk.created: created = chunk.created
            for choice in (chunk.choices or []):
                idx = choice.index
                delta = choice.delta
                if not delta: continue
                if delta.role: roles[idx] = delta.role
                if delta.content: merged_content.setdefault(idx, []).append(delta.content)
                if choice.finish_reason: finish_reasons[idx] = choice.finish_reason
        all_indices = set(list(merged_content.keys()) + list(finish_reasons.keys()) + list(roles.keys()))
        choices = []
        for idx in sorted(all_indices):
            content = "".join(merged_content.get(idx, [])) or None
            msg = ChatMessage(role=roles.get(idx, "assistant"), content=content)
            choices.append(Choice(index=idx, message=msg, finish_reason=finish_reasons.get(idx, "stop")))
        return ChatCompletion(id=cid, object="chat.completion", created=created, model=model,
                              choices=choices, usage=self._collected[-1].usage if self._collected else None)


class _HTTPTransport:
    def __init__(self, base_url: str, api_key: str = None, timeout: float = 600.0,
                 max_retries: int = 2, default_headers: dict = None, verify_ssl: bool = True, proxy: str = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.default_headers = default_headers or {}
        self.verify_ssl = verify_ssl
        self.proxy = proxy
        self._ssl_context = ssl.create_default_context()
        if not self.verify_ssl:
            self._ssl_context.check_hostname = False
            self._ssl_context.verify_mode = ssl.CERT_NONE

    def _build_headers(self, extra: dict = None) -> dict:
        h = {"User-Agent": "31Mesh-API/1.0", "Accept": "application/json", "Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        h.update(self.default_headers)
        if extra: h.update(extra)
        return h

    def _handle_error(self, status: int, body: str, url: str):
        try:
            eb = json.loads(body)
            msg = eb.get("error", {}).get("message", body) if isinstance(eb.get("error"), dict) else str(eb.get("error", body))
        except (json.JSONDecodeError, AttributeError):
            msg = body or f"HTTP {status}"
        m = {400: BadRequestError, 401: AuthenticationError, 403: PermissionDeniedError,
             404: NotFoundError, 429: RateLimitError}
        cls = m.get(status, InternalServerError if status >= 500 else APIError)
        raise cls(message=msg, status_code=status, body=body)

    def request(self, method: str, path: str, body: dict = None, headers: dict = None,
                stream: bool = False) -> Union[dict, Iterator[str]]:
        url = f"{self.base_url}{path}"
        req_h = self._build_headers(headers)
        data = json.dumps(body, default=str).encode("utf-8") if body else None
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                req = urllib.request.Request(url=url, data=data, headers=req_h, method=method.upper())
                if self.proxy:
                    ph = urllib.request.ProxyHandler({"http": self.proxy, "https": self.proxy})
                    opener = urllib.request.build_opener(ph, urllib.request.HTTPSHandler(context=self._ssl_context))
                else:
                    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=self._ssl_context))
                resp = opener.open(req, timeout=self.timeout)
                if stream:
                    return self._stream_response(resp)
                rb = resp.read().decode("utf-8", errors="replace")
                try: return json.loads(rb)
                except json.JSONDecodeError: return {"raw": rb}
            except urllib.error.HTTPError as e:
                eb = e.read().decode("utf-8", errors="replace") if e.fp else ""
                if e.code in (429,) and attempt < self.max_retries:
                    ra = e.headers.get("Retry-After", str(2**attempt))
                    try: wt = float(ra)
                    except ValueError: wt = 2**attempt
                    time.sleep(wt); last_error = e; continue
                if e.code >= 500 and attempt < self.max_retries:
                    time.sleep(2**attempt); last_error = e; continue
                self._handle_error(e.code, eb, url)
            except urllib.error.URLError as e:
                if attempt < self.max_retries: time.sleep(2**attempt); last_error = e; continue
                raise APIConnectionError(message=f"Connection error: {e.reason}")
            except TimeoutError as e:
                if attempt < self.max_retries: time.sleep(2**attempt); last_error = e; continue
                raise APITimeoutError(message=f"Timed out after {self.timeout}s")
        raise APIConnectionError(message=f"Max retries exceeded. Last: {last_error}")

    def _stream_response(self, response) -> Iterator[str]:
        buf = b""
        while True:
            chunk = response.read(1)
            if not chunk:
                if buf.strip(): yield buf.decode("utf-8", errors="replace").strip()
                break
            buf += chunk
            if chunk == b"\n":
                line = buf.decode("utf-8", errors="replace").strip()
                if line: yield line
                buf = b""


class _Completions:
    def __init__(self, transport: _HTTPTransport, chat_path: str = "/chat/completions"):
        self._transport = transport
        self._chat_path = chat_path

    def create(self, model: str = None, messages: List[dict] = None, stream: bool = False,
               temperature: float = None, max_tokens: int = None, top_p: float = None,
               frequency_penalty: float = None, presence_penalty: float = None,
               stop: Union[str, List[str]] = None, tools: List[dict] = None,
               tool_choice: Union[str, dict] = None, response_format: dict = None,
               seed: int = None, **kwargs) -> Union[ChatCompletion, Stream]:
        params = {"model": model, "messages": messages, "stream": stream}
        if temperature is not None: params["temperature"] = temperature
        if max_tokens is not None: params["max_tokens"] = max_tokens
        if top_p is not None: params["top_p"] = top_p
        if frequency_penalty is not None: params["frequency_penalty"] = frequency_penalty
        if presence_penalty is not None: params["presence_penalty"] = presence_penalty
        if stop is not None: params["stop"] = stop
        if tools is not None: params["tools"] = tools
        if tool_choice is not None: params["tool_choice"] = tool_choice
        if response_format is not None: params["response_format"] = response_format
        if seed is not None: params["seed"] = seed
        params.update(kwargs)
        raw = self._transport.request("POST", self._chat_path, body=params, stream=stream)
        if stream:
            return Stream(self._parse_chunks(raw))
        return self._parse_completion(raw)

    def _parse_chunks(self, raw_iterator: Iterator[str]) -> Iterator[ChatCompletionChunk]:
        for line in raw_iterator:
            if line.startswith("data: "):
                data_str = line[6:]
                if data_str.strip() in ("", "[DONE]"):
                    continue
                try:
                    data = json.loads(data_str)
                    yield self._parse_chunk(data)
                except json.JSONDecodeError:
                    continue

    def _parse_message(self, data: dict) -> ChatMessage:
        tcs = None
        if data.get("tool_calls"):
            tcs = [ToolCall(id=tc.get("id"), type=tc.get("type", "function"),
                            function=FunctionCall(name=tc.get("function", {}).get("name"),
                                                  arguments=tc.get("function", {}).get("arguments")))
                   for tc in data["tool_calls"]]
        fc = None
        if data.get("function_call"):
            fc = FunctionCall(name=data["function_call"].get("name"), arguments=data["function_call"].get("arguments"))
        return ChatMessage(role=data.get("role"), content=data.get("content"), name=data.get("name"),
                           tool_calls=tcs, function_call=fc, tool_call_id=data.get("tool_call_id"),
                           refusal=data.get("refusal"),
                           reasoning_content=data.get("reasoning_content") or data.get("reasoning"),
                           thought=data.get("thought"))

    def _parse_delta(self, data: dict) -> DeltaMessage:
        tcs = None
        if data.get("tool_calls"):
            tcs = []
            for tc in data["tool_calls"]:
                t = ToolCall(id=tc.get("id"), type=tc.get("type", "function"),
                             function=FunctionCall(name=tc.get("function", {}).get("name"),
                                                   arguments=tc.get("function", {}).get("arguments")))
                if "index" in tc: t.index = tc["index"]
                tcs.append(t)
        fc = None
        if data.get("function_call"):
            fc = FunctionCall(name=data["function_call"].get("name"), arguments=data["function_call"].get("arguments"))
        return DeltaMessage(role=data.get("role"), content=data.get("content"), tool_calls=tcs,
                            function_call=fc, refusal=data.get("refusal"),
                            reasoning_content=data.get("reasoning_content") or data.get("reasoning"),
                            thought=data.get("thought"))

    def _parse_usage(self, data: dict) -> Optional[Usage]:
        if not data: return None
        return Usage(prompt_tokens=data.get("prompt_tokens", 0), completion_tokens=data.get("completion_tokens", 0),
                     total_tokens=data.get("total_tokens", 0))

    def _parse_completion(self, data: dict) -> ChatCompletion:
        choices = []
        for c in data.get("choices", []):
            choices.append(Choice(index=c.get("index", 0), message=self._parse_message(c.get("message", {})),
                                  finish_reason=c.get("finish_reason")))
        return ChatCompletion(id=data.get("id"), object=data.get("object", "chat.completion"),
                              created=data.get("created"), model=data.get("model"), choices=choices,
                              usage=self._parse_usage(data.get("usage")))

    def _parse_chunk(self, data: dict) -> ChatCompletionChunk:
        choices = []
        for c in data.get("choices", []):
            choices.append(StreamChoice(index=c.get("index", 0), delta=self._parse_delta(c.get("delta", {})),
                                        finish_reason=c.get("finish_reason")))
        return ChatCompletionChunk(id=data.get("id"), object=data.get("object", "chat.completion.chunk"),
                                   created=data.get("created"), model=data.get("model"), choices=choices,
                                   usage=self._parse_usage(data.get("usage")))


class Client:
    def __init__(self, api_key: str = None, base_url: str = None, timeout: float = 600.0,
                 max_retries: int = 2, default_headers: dict = None, verify_ssl: bool = True, proxy: str = None):
        self.api_key = api_key
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self._transport = _HTTPTransport(self.base_url, api_key, timeout, max_retries, default_headers, verify_ssl, proxy)
        self.chat = _ChatCompletions(self._transport)


class _ChatCompletions:
    def __init__(self, transport: _HTTPTransport):
        self.completions = _Completions(transport)


class ToolDefinition:
    @staticmethod
    def function(name: str, description: str = "", parameters: dict = None, strict: bool = None) -> dict:
        fd = {"type": "function", "function": {"name": name, "description": description,
                                                "parameters": parameters or {"type": "object", "properties": {}, "required": []}}}
        if strict is not None: fd["function"]["strict"] = strict
        return fd

    @staticmethod
    def from_callable(func: Callable, description: str = None) -> dict:
        import inspect
        sig = inspect.signature(func)
        properties = {}
        required = []
        tm = {str: "string", int: "integer", float: "number", bool: "boolean", list: "array", dict: "object"}
        for pn, p in sig.parameters.items():
            if pn in ("self", "cls"): continue
            ann = p.annotation
            pt = tm.get(ann, "string")
            properties[pn] = {"type": pt}
            if p.default == inspect.Parameter.empty: required.append(pn)
            else: properties[pn]["default"] = p.default
        desc = description or func.__doc__ or f"Function: {func.__name__}"
        return ToolDefinition.function(name=func.__name__, description=desc.strip(),
                                       parameters={"type": "object", "properties": properties, "required": required})

    @staticmethod
    def response_format_json(name: str = "json_response", schema: dict = None, strict: bool = True) -> dict:
        r = {"type": "json_schema", "json_schema": {"name": name, "strict": strict}}
        if schema: r["json_schema"]["schema"] = schema
        return r

    @staticmethod
    def response_format_text() -> dict:
        return {"type": "text"}

    @staticmethod
    def response_format_json_object() -> dict:
        return {"type": "json_object"}


class ToolExecutor:
    def __init__(self):
        self._tools: Dict[str, Callable] = {}
        self._definitions: List[dict] = []

    def register(self, func: Callable = None, *, name: str = None, description: str = None):
        def decorator(f):
            tn = name or f.__name__
            self._tools[tn] = f
            td = ToolDefinition.from_callable(f, description)
            if name: td["function"]["name"] = tn
            self._definitions.append(td)
            return f
        if func is not None: return decorator(func)
        return decorator

    @property
    def definitions(self) -> List[dict]:
        return self._definitions

    def execute(self, tool_name: str, arguments: Union[str, dict]) -> str:
        if tool_name not in self._tools:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})
        if isinstance(arguments, str):
            try: arguments = json.loads(arguments)
            except json.JSONDecodeError: return json.dumps({"error": f"Invalid JSON: {arguments}"})
        try:
            result = self._tools[tool_name](**arguments)
            if isinstance(result, str): return result
            return json.dumps(result, default=str)
        except Exception as e: return json.dumps({"error": str(e)})

    def execute_tool_calls(self, tool_calls: List[ToolCall]) -> List[dict]:
        msgs = []
        for tc in tool_calls:
            result = self.execute(tc.function.name, tc.function.arguments)
            msgs.append({"role": "tool", "tool_call_id": tc.id, "content": result})
        return msgs

    def run_conversation(self, client: Client, model: str, messages: List[dict],
                         max_iterations: int = 10, **kwargs) -> ChatCompletion:
        msgs = list(messages)
        kwargs.pop("tools", None); kwargs.pop("stream", None)
        for _ in range(max_iterations):
            resp = client.chat.completions.create(model=model, messages=msgs,
                                                  tools=self._definitions, stream=False, **kwargs)
            choice = resp.choices[0]
            am = choice.message
            ad = {"role": "assistant", "content": am.content}
            if am.tool_calls: ad["tool_calls"] = [tc.to_dict() for tc in am.tool_calls]
            msgs.append(ad)
            if not am.tool_calls or choice.finish_reason == "stop":
                return resp
            msgs.extend(self.execute_tool_calls(am.tool_calls))
        return resp


class Conversation:
    def __init__(self, client: Client = None, model: str = None, system: str = None,
                 tools: List[dict] = None, tool_executor: ToolExecutor = None,
                 max_history: int = None, **default_params):
        self.client = client
        self.model = model
        self.tools = tools
        self.tool_executor = tool_executor
        self.max_history = max_history
        self.default_params = default_params
        self.messages: List[dict] = []
        self._total_tokens = 0
        if system: self.messages.append({"role": "system", "content": system})

    def add_message(self, role: str, content: Union[str, list], **kwargs):
        msg = {"role": role, "content": content}
        msg.update(kwargs)
        self.messages.append(msg)
        self._trim_history()
        return self

    def add_user(self, content: Union[str, list], **kwargs):
        return self.add_message("user", content, **kwargs)

    def add_assistant(self, content: str, **kwargs):
        return self.add_message("assistant", content, **kwargs)

    def add_system(self, content: str):
        return self.add_message("system", content)

    def _trim_history(self):
        if self.max_history is None: return
        system = [m for m in self.messages if m.get("role") == "system"]
        non_sys = [m for m in self.messages if m.get("role") != "system"]
        if len(non_sys) > self.max_history: non_sys = non_sys[-self.max_history:]
        self.messages = system + non_sys

    def send(self, content: Union[str, list] = None, stream: bool = False, **kwargs) -> Union[ChatCompletion, Stream]:
        if content is not None: self.add_user(content)
        params = {**self.default_params, **kwargs}
        if self.tools: params["tools"] = self.tools
        if self.tool_executor and self.tools:
            return self.tool_executor.run_conversation(self.client, self.model, self.messages, **params)
        resp = self.client.chat.completions.create(model=self.model, messages=self.messages, stream=stream, **params)
        if stream: return resp
        choice = resp.choices[0]
        am = {"role": "assistant", "content": choice.message.content}
        if choice.message.tool_calls: am["tool_calls"] = [tc.to_dict() for tc in choice.message.tool_calls]
        self.messages.append(am)
        if resp.usage: self._total_tokens += resp.usage.total_tokens
        return resp

    def chat(self, content: str, **kwargs) -> str:
        r = self.send(content, stream=False, **kwargs)
        return r.choices[0].message.content or ""

    @property
    def total_tokens(self) -> int:
        return self._total_tokens

    def clear(self, keep_system: bool = True):
        if keep_system: self.messages = [m for m in self.messages if m.get("role") == "system"]
        else: self.messages = []
        self._total_tokens = 0

    def fork(self) -> "Conversation":
        n = Conversation(client=self.client, model=self.model, tools=self.tools,
                         tool_executor=self.tool_executor, max_history=self.max_history, **self.default_params)
        n.messages = copy.deepcopy(self.messages)
        n._total_tokens = self._total_tokens
        return n

    def to_dict(self) -> dict:
        return {"model": self.model, "messages": self.messages, "total_tokens": self._total_tokens}

    def save(self, filepath: str):
        with open(filepath, "w") as f: json.dump(self.to_dict(), f, indent=2, default=str)

    @classmethod
    def load(cls, filepath: str, client: Client = None, **kwargs) -> "Conversation":
        with open(filepath) as f: data = json.load(f)
        c = cls(client=client, model=data.get("model"), **kwargs)
        c.messages = data.get("messages", [])
        c._total_tokens = data.get("total_tokens", 0)
        return c


class MessageBuilder:
    @staticmethod
    def user(content: Union[str, list], **kwargs) -> dict:
        return {"role": "user", "content": content, **kwargs}

    @staticmethod
    def system(content: str, **kwargs) -> dict:
        return {"role": "system", "content": content, **kwargs}

    @staticmethod
    def assistant(content: str = None, tool_calls: list = None, **kwargs) -> dict:
        m = {"role": "assistant"}
        if content is not None: m["content"] = content
        if tool_calls: m["tool_calls"] = tool_calls
        m.update(kwargs)
        return m

    @staticmethod
    def tool(content: str, tool_call_id: str, **kwargs) -> dict:
        return {"role": "tool", "content": content, "tool_call_id": tool_call_id, **kwargs}

    @staticmethod
    def image_url(text: str, image_url: str, detail: str = "auto") -> dict:
        return {"role": "user", "content": [{"type": "text", "text": text},
                                             {"type": "image_url", "image_url": {"url": image_url, "detail": detail}}]}

    @staticmethod
    def image_file(text: str, file_path: str, detail: str = "auto") -> dict:
        with open(file_path, "rb") as f:
            data = base64.b64encode(f.read()).decode("utf-8")
        mt = mimetypes.guess_type(file_path)[0] or "image/png"
        return MessageBuilder.image_url(text, f"data:{mt};base64,{data}", detail)
