// ── MCP OAuth Flow ───────────────────────────────────────────────────────────
// Implements PKCE-based OAuth 2.0 authorization for MCP HTTP servers.
// Supports dynamic client registration, token caching, and automatic refresh.
// ──────────────────────────────────────────────────────────────────────────────

import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as http from 'node:http';
import * as https from 'node:https';
import { URL, URLSearchParams } from 'node:url';
import { randomUUID } from 'node:crypto';
import type {
  MCPServerConfig,
  OAuthInitResult,
  OAuthCompleteResult,
  OAuthTokenCache,
} from '../contracts/interfaces';

// ── Logger ───────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-oauth] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-oauth] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-oauth] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.MCP_OAUTH_DEBUG) console.error(`[mcp-oauth] DEBUG: ${msg}`, ...args);
  },
};

// ── OAuth Flow Manager ───────────────────────────────────────────────────────

export class OAuthFlow {
  private tokenDir: string;

  constructor(tokenDir?: string) {
    this.tokenDir = tokenDir || path.join(
      process.env.HOME || '/tmp',
      '.alien',
      'mcp-tokens'
    );
    fs.mkdirSync(this.tokenDir, { recursive: true });
  }

  // ── PKCE Authorization ─────────────────────────────────────────────────────

  /**
   * Initiate the OAuth authorization flow using PKCE.
   * Returns the authorization URL for the user to visit, along with
   * the PKCE code verifier and state for completing the flow.
   */
  async initiateAuth(config: MCPServerConfig): Promise<OAuthInitResult> {
    const oauth = config.oauth;
    if (!oauth) throw new Error(`No OAuth config for server "${config.name}"`);

    // Generate PKCE values
    const codeVerifier = this.generateCodeVerifier();
    const codeChallenge = this.generateCodeChallenge(codeVerifier);
    const state = randomUUID();

    // Determine auth URL
    let authUrl: string;
    if (oauth.authUrl) {
      authUrl = oauth.authUrl;
    } else if (oauth.clientRegistrationUrl) {
      // Dynamic client registration
      const registration = await this.registerClient(config);
      authUrl = registration.authUrl;
      // Save the obtained client_id
      oauth.clientId = registration.clientId;
    } else {
      throw new Error(
        `OAuth configuration for "${config.name}" must include authUrl or clientRegistrationUrl`
      );
    }

    // Default redirect URI (localhost receiver)
    const redirectUri = 'http://localhost:34881/callback';

    // Build authorization URL
    const params = new URLSearchParams({
      response_type: 'code',
      client_id: oauth.clientId || 'unknown',
      redirect_uri: redirectUri,
      code_challenge: codeChallenge,
      code_challenge_method: 'S256',
      state,
      scope: oauth.scopes?.join(' ') || 'openid profile email',
    });

    const fullAuthUrl = `${authUrl}?${params.toString()}`;

    log.info(`OAuth initiated for "${config.name}": ${fullAuthUrl}`);

    // Cache the code verifier temporarily (keyed by state) for completion
    this.cacheCodeVerifier(state, codeVerifier);

    return {
      authUrl: fullAuthUrl,
      state,
      codeVerifier,
    };
  }

  /**
   * Complete the OAuth authorization flow by exchanging the authorization
   * code for tokens. Must be called after the user authorizes the application.
   *
   * @param config - The server config
   * @param redirectUrl - The full redirect URL (including the code and state params)
   * @param codeVerifier - The PKCE code verifier from initiateAuth
   */
  async completeAuth(
    config: MCPServerConfig,
    redirectUrl: string,
    codeVerifier: string
  ): Promise<OAuthCompleteResult> {
    const oauth = config.oauth;
    if (!oauth) throw new Error(`No OAuth config for server "${config.name}"`);

    // Parse the redirect URL to extract the code and state
    const parsedUrl = new URL(redirectUrl);
    const code = parsedUrl.searchParams.get('code');
    const state = parsedUrl.searchParams.get('state');

    if (!code) throw new Error('No authorization code in redirect URL');
    if (!state) throw new Error('No state parameter in redirect URL');

    // Determine token URL
    let tokenUrl: string;
    if (oauth.tokenUrl) {
      tokenUrl = oauth.tokenUrl;
    } else if (oauth.authUrl) {
      // Infer token URL from auth URL (common convention)
      tokenUrl = oauth.authUrl.replace(/\/authorize$/, '/token')
        .replace(/\/auth$/, '/token')
        .replace(/\/v1\/auth$/, '/v1/token');
    } else {
      throw new Error('Cannot determine token URL');
    }

    const redirectUri = 'http://localhost:34881/callback';

    // Exchange code for tokens
    const body = new URLSearchParams({
      grant_type: 'authorization_code',
      code,
      redirect_uri: redirectUri,
      client_id: oauth.clientId || 'unknown',
      code_verifier: codeVerifier,
    });

    log.info(`Completing OAuth for "${config.name}", exchanging code for tokens...`);

    const tokenResponse = await this.httpPost(tokenUrl, body.toString(), {
      'Content-Type': 'application/x-www-form-urlencoded',
    });

    const data = tokenResponse as Record<string, unknown>;

    if (data.error) {
      throw new Error(`OAuth token exchange failed: ${data.error} - ${data.error_description || ''}`);
    }

    const accessToken = data.access_token as string;
    const refreshToken = data.refresh_token as string | undefined;
    const expiresIn = data.expires_in as number | undefined;
    const scope = data.scope as string | undefined;

    const result: OAuthCompleteResult = {
      accessToken,
      refreshToken,
      expiresAt: expiresIn ? Date.now() + expiresIn * 1000 : undefined,
      scope,
    };

    // Cache the tokens
    await this.cacheTokens(config.name, result);

    log.info(`OAuth completed for "${config.name}"`);

    return result;
  }

  // ── Token Management ───────────────────────────────────────────────────────

  /**
   * Refresh the access token using the refresh token.
   */
  async refreshToken(serverName: string): Promise<string> {
    const cached = this.loadCachedTokens(serverName);
    if (!cached) {
      throw new Error(`No cached tokens found for "${serverName}"`);
    }

    if (!cached.refreshToken) {
      throw new Error(`No refresh token available for "${serverName}"`);
    }

    // Find the config for this server
    const config = this.findServerConfig(serverName);
    if (!config?.oauth) {
      throw new Error(`No OAuth config found for "${serverName}"`);
    }

    let tokenUrl: string;
    if (config.oauth.tokenUrl) {
      tokenUrl = config.oauth.tokenUrl;
    } else if (config.oauth.authUrl) {
      tokenUrl = config.oauth.authUrl.replace(/\/authorize$/, '/token');
    } else {
      throw new Error('Cannot determine token URL for refresh');
    }

    const body = new URLSearchParams({
      grant_type: 'refresh_token',
      refresh_token: cached.refreshToken,
      client_id: config.oauth.clientId || 'unknown',
    });

    log.info(`Refreshing token for "${serverName}"...`);

    const response = await this.httpPost(tokenUrl, body.toString(), {
      'Content-Type': 'application/x-www-form-urlencoded',
    });

    const data = response as Record<string, unknown>;

    if (data.error) {
      throw new Error(`Token refresh failed: ${data.error}`);
    }

    const result: OAuthCompleteResult = {
      accessToken: data.access_token as string,
      refreshToken: (data.refresh_token as string) || cached.refreshToken,
      expiresAt: data.expires_in ? Date.now() + (data.expires_in as number) * 1000 : undefined,
      scope: data.scope as string | undefined,
    };

    // Update cache
    await this.cacheTokens(serverName, result);

    return result.accessToken;
  }

  /**
   * Get a valid access token (refreshing if necessary).
   */
  async getValidToken(serverName: string): Promise<string> {
    const cached = this.loadCachedTokens(serverName);
    if (!cached) {
      throw new Error(`No cached tokens for "${serverName}"`);
    }

    // Check if token is expired or about to expire (within 60s)
    if (cached.expiresAt && cached.expiresAt > Date.now() + 60000) {
      return cached.accessToken;
    }

    // Token expired or expiring soon, refresh
    return this.refreshToken(serverName);
  }

  /**
   * Clear cached tokens for a server.
   */
  async clearTokens(serverName: string): Promise<void> {
    const tokenPath = this.getTokenPath(serverName);
    if (fs.existsSync(tokenPath)) {
      fs.unlinkSync(tokenPath);
      log.info(`Cleared cached tokens for "${serverName}"`);
    }
  }

  /**
   * Check if cached tokens exist and are valid for a server.
   */
  hasValidTokens(serverName: string): boolean {
    const cached = this.loadCachedTokens(serverName);
    if (!cached) return false;
    if (cached.expiresAt && cached.expiresAt <= Date.now()) {
      // Could still be refreshed if we have a refresh token
      return !!cached.refreshToken;
    }
    return true;
  }

  // ── Private Helpers ─────────────────────────────────────────────────────────

  /**
   * Generate a PKCE code verifier (random string, 43-128 chars).
   */
  private generateCodeVerifier(): string {
    const buffer = crypto.randomBytes(64);
    return buffer.toString('base64url').slice(0, 128);
  }

  /**
   * Generate a PKCE code challenge (S256) from the verifier.
   */
  private generateCodeChallenge(verifier: string): string {
    const hash = crypto.createHash('sha256').update(verifier).digest();
    return hash.toString('base64url');
  }

  /**
   * Cache a code verifier temporarily for the completion step.
   */
  private cacheCodeVerifier(state: string, codeVerifier: string): void {
    const cachePath = path.join(this.tokenDir, `.verifier-${state}.json`);
    fs.writeFileSync(cachePath, JSON.stringify({ state, codeVerifier, createdAt: Date.now() }));
    // Auto-cleanup after 10 minutes
    setTimeout(() => {
      try { if (fs.existsSync(cachePath)) fs.unlinkSync(cachePath); } catch { /* ignore */ }
    }, 600000);
  }

  /**
   * Retrieve a cached code verifier by state.
   */
  private getCachedCodeVerifier(state: string): string | null {
    const cachePath = path.join(this.tokenDir, `.verifier-${state}.json`);
    if (!fs.existsSync(cachePath)) return null;

    try {
      const data = JSON.parse(fs.readFileSync(cachePath, 'utf-8'));
      return data.codeVerifier as string;
    } catch {
      return null;
    }
  }

  /**
   * Perform dynamic client registration (RFC 7591).
   */
  private async registerClient(config: MCPServerConfig): Promise<{
    clientId: string;
    authUrl: string;
  }> {
    const registrationUrl = config.oauth!.clientRegistrationUrl!;
    log.info(`Performing dynamic client registration at ${registrationUrl}`);

    const body = JSON.stringify({
      client_name: `ALIEN-MCP-${config.name}`,
      redirect_uris: ['http://localhost:34881/callback'],
      grant_types: ['authorization_code', 'refresh_token'],
      token_endpoint_auth_method: 'none', // PKCE
      application_type: 'web',
    });

    const response = await this.httpPost(registrationUrl, body, {
      'Content-Type': 'application/json',
    });

    const data = response as Record<string, unknown>;

    if (!data.client_id) {
      throw new Error(`Dynamic client registration failed: ${JSON.stringify(data)}`);
    }

    log.info(`Registered OAuth client for "${config.name}": ${data.client_id}`);

    // Infer auth URL from registration endpoint
    const authUrl = (config.oauth!.authUrl) || registrationUrl.replace(/\/register.*$/, '/authorize');

    return {
      clientId: data.client_id as string,
      authUrl,
    };
  }

  /**
   * Cache tokens to disk.
   */
  private async cacheTokens(serverName: string, result: OAuthCompleteResult): Promise<void> {
    const cache: OAuthTokenCache = {
      serverName,
      accessToken: result.accessToken,
      refreshToken: result.refreshToken,
      expiresAt: result.expiresAt,
      scope: result.scope,
      updatedAt: new Date().toISOString(),
    };

    const tokenPath = this.getTokenPath(serverName);
    fs.writeFileSync(tokenPath, JSON.stringify(cache, null, 2));
    // Secure the file (owner read/write only)
    try {
      fs.chmodSync(tokenPath, 0o600);
    } catch {
      // Windows may not support chmod
    }

    log.debug(`Tokens cached for "${serverName}"`);
  }

  /**
   * Load cached tokens from disk.
   */
  private loadCachedTokens(serverName: string): OAuthTokenCache | null {
    const tokenPath = this.getTokenPath(serverName);
    if (!fs.existsSync(tokenPath)) return null;

    try {
      return JSON.parse(fs.readFileSync(tokenPath, 'utf-8')) as OAuthTokenCache;
    } catch {
      return null;
    }
  }

  /**
   * Get the file path for cached tokens.
   */
  private getTokenPath(serverName: string): string {
    const safeName = serverName.replace(/[^a-zA-Z0-9_-]/g, '_');
    return path.join(this.tokenDir, `${safeName}.json`);
  }

  /**
   * Find the server config (from the token cache).
   * In production, this would be injected or looked up from a registry.
   */
  private findServerConfig(serverName: string): MCPServerConfig | null {
    // Check if there's a stored config in the token dir
    const configPath = path.join(this.tokenDir, '..', 'mcp-installed', `${serverName}-config.json`);
    if (fs.existsSync(configPath)) {
      try {
        return JSON.parse(fs.readFileSync(configPath, 'utf-8')) as MCPServerConfig;
      } catch {
        return null;
      }
    }
    return null;
  }

  /**
   * Make an HTTP POST request with JSON or form-encoded body.
   */
  private httpPost(
    urlStr: string,
    body: string,
    headers: Record<string, string>
  ): Promise<unknown> {
    return new Promise((resolve, reject) => {
      const url = new URL(urlStr);
      const isHttps = url.protocol === 'https:';
      const protocol = isHttps ? https : http;

      const options: https.RequestOptions = {
        hostname: url.hostname,
        port: url.port || (isHttps ? 443 : 80),
        path: url.pathname + url.search,
        method: 'POST',
        headers: {
          'Content-Length': Buffer.byteLength(body).toString(),
          ...headers,
        },
        timeout: 15000,
      };

      const req = protocol.request(options, (res) => {
        let data = '';
        res.on('data', (chunk: Buffer) => { data += chunk.toString(); });
        res.on('end', () => {
          if (res.statusCode && res.statusCode >= 400) {
            reject(new Error(`HTTP ${res.statusCode}: ${data}`));
            return;
          }

          // Try JSON, fall back to form-encoded
          try {
            resolve(JSON.parse(data));
          } catch {
            // Try form-encoded response
            const params = new URLSearchParams(data);
            const result: Record<string, string> = {};
            for (const [key, value] of params) {
              result[key] = value;
            }
            resolve(result);
          }
        });
      });

      req.on('error', reject);
      req.on('timeout', () => {
        req.destroy();
        reject(new Error('OAuth HTTP request timed out'));
      });

      req.write(body);
      req.end();
    });
  }
}
