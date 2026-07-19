// ── mTLS Certificate Manager ─────────────────────────────────────────────────
// Resolves mTLS client certificates from MCPServerConfig for secure
// transport-level authentication with MCP servers.
// ──────────────────────────────────────────────────────────────────────────────

import * as crypto from 'node:crypto';
import * as fs from 'node:fs';
import * as path from 'node:path';
import * as https from 'node:https';
import type { MCPServerConfig, mTLSResolvedConfig } from '../contracts/interfaces';

// ── Logger ───────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-mtls] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-mtls] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-mtls] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.MCP_MTLS_DEBUG) console.error(`[mcp-mtls] DEBUG: ${msg}`, ...args);
  },
};

// ── mTLS Manager ─────────────────────────────────────────────────────────────

export class mTLSManager {
  /**
   * Resolve mTLS client certificate and key from an MCPServerConfig.
   *
   * Accepts the following config formats:
   *   - clientCert: string       — single combined PEM file path
   *   - clientCert: [string]     — [certPath] single combined PEM
   *   - clientCert: [string, string] — [certPath, keyPath] separate files
   *   - clientCert: [string, string, string] — [certPath, keyPath, passphrase]
   *
   * All paths support ~ expansion to $HOME.
   *
   * @param config - The MCP server configuration
   * @returns Resolved cert and key buffers, or null if mTLS is not configured
   */
  static resolveCert(config: MCPServerConfig): mTLSResolvedConfig | null {
    if (config.auth !== 'mtls') return null;
    if (!config.clientCert) return null;

    const certPaths = this.normalizeCertPaths(config.clientCert);
    if (certPaths.length === 0) return null;

    try {
      // Resolve paths with ~ expansion
      const certPath = this.resolvePath(certPaths[0]);
      if (!fs.existsSync(certPath)) {
        log.warn(`mTLS cert file not found: ${certPath}`);
        return null;
      }

      const cert = fs.readFileSync(certPath);

      let key: Buffer;
      let passphrase: string | undefined;

      if (certPaths.length >= 2) {
        // Separate key file
        const keyPath = this.resolvePath(certPaths[1]);
        if (!fs.existsSync(keyPath)) {
          log.warn(`mTLS key file not found: ${keyPath}`);
          return null;
        }
        key = fs.readFileSync(keyPath);

        if (certPaths.length >= 3) {
          passphrase = certPaths[2];
        }
      } else {
        // Combined PEM file (contains both cert and key)
        key = cert;
        passphrase = config.clientKeyPassphrase;
      }

      log.info(`mTLS certificates resolved for "${config.name}"`);

      return { cert, key, passphrase };
    } catch (err) {
      log.error(`Failed to resolve mTLS cert for "${config.name}": ${(err as Error).message}`);
      return null;
    }
  }

  /**
   * Create HTTPS agent options for use with HTTPS requests.
   * Returns null if mTLS is not configured.
   *
   * @param config - The MCP server configuration
   * @returns HTTPS agent options with mTLS cert/key, or null
   */
  static createAgentOptions(config: MCPServerConfig): https.AgentOptions | null {
    if (config.auth !== 'mtls') return null;

    const resolved = this.resolveCert(config);
    if (!resolved) return null;

    const options: https.AgentOptions = {
      cert: resolved.cert,
      key: resolved.key,
    };

    if (resolved.passphrase) {
      options.passphrase = resolved.passphrase;
    }

    // Enable strict certificate validation
    options.rejectUnauthorized = true;

    // Set minimum TLS version to 1.2 for security
    options.secureOptions = crypto.constants.SSL_OP_NO_SSLv3 | crypto.constants.SSL_OP_NO_TLSv1 | crypto.constants.SSL_OP_NO_TLSv1_1;

    log.info(`mTLS agent options created for "${config.name}"`);

    return options;
  }

  /**
   * Create an HTTPS agent with mTLS configuration.
   * Returns null if mTLS is not configured.
   *
   * @param config - The MCP server configuration
   * @returns HTTPS agent instance, or null
   */
  static createAgent(config: MCPServerConfig): https.Agent | null {
    const options = this.createAgentOptions(config);
    if (!options) return null;

    return new https.Agent(options);
  }

  /**
   * Validate that the mTLS configuration is complete and all files exist.
   * Returns an array of error messages (empty if valid).
   *
   * @param config - The MCP server configuration
   * @returns Array of validation error messages
   */
  static validateConfig(config: MCPServerConfig): string[] {
    const errors: string[] = [];

    if (config.auth !== 'mtls') return errors;

    if (!config.clientCert) {
      errors.push('mTLS requires clientCert to be configured');
      return errors;
    }

    const certPaths = this.normalizeCertPaths(config.clientCert);

    if (certPaths.length === 0) {
      errors.push('Invalid clientCert configuration');
      return errors;
    }

    const certPath = this.resolvePath(certPaths[0]);
    if (!fs.existsSync(certPath)) {
      errors.push(`Certificate file not found: ${certPath}`);
    }

    if (certPaths.length >= 2) {
      const keyPath = this.resolvePath(certPaths[1]);
      if (!fs.existsSync(keyPath)) {
        errors.push(`Key file not found: ${keyPath}`);
      }
    }

    return errors;
  }

  /**
   * Get the distinguished name (DN) from the client certificate for logging.
   * Returns null if the certificate can't be read.
   */
  static getCertificateDN(config: MCPServerConfig): string | null {
    try {
      const resolved = this.resolveCert(config);
      if (!resolved) return null;

      // Parse the certificate to extract the subject
      const certPem = resolved.cert.toString('utf-8');
      const subjectMatch = certPem.match(/Subject:\s*(.+)/);
      if (subjectMatch) return subjectMatch[1].trim();

      // Try to extract from the PEM text
      const dnMatch = certPem.match(/subject=\s*([^\n]+)/);
      if (dnMatch) return dnMatch[1].trim();

      return 'unknown';
    } catch {
      return null;
    }
  }

  // ── Private Helpers ─────────────────────────────────────────────────────────

  /**
   * Normalize the clientCert config to an array of path strings.
   */
  private static normalizeCertPaths(clientCert: string | string[]): string[] {
    if (Array.isArray(clientCert)) {
      return clientCert.filter((p): p is string => typeof p === 'string' && p.length > 0);
    }
    if (typeof clientCert === 'string' && clientCert.length > 0) {
      return [clientCert];
    }
    return [];
  }

  /**
   * Resolve a file path, expanding ~ to $HOME.
   */
  private static resolvePath(filePath: string): string {
    if (filePath.startsWith('~/') || filePath === '~') {
      const home = process.env.HOME || process.env.USERPROFILE || '/tmp';
      return filePath.replace(/^~/, home);
    }
    return path.resolve(filePath);
  }
}


