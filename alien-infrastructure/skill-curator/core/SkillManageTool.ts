import { mkdir, readdir, readFile, unlink, writeFile } from 'node:fs/promises';
import { join, resolve, basename } from 'node:path';
import { SkillIndex, type SkillIndexEntry } from './SkillIndex';
import { ApprovalGate, type PendingWrite } from '../review/ApprovalGate';

// ── Types ─────────────────────────────────────────────────────────────

export interface SkillManageInput {
  action: 'create' | 'patch' | 'edit' | 'delete' | 'write_file' | 'remove_file';
  name: string;
  category?: string;
  content?: string;
  old_string?: string;
  new_string?: string;
  file_path?: string;
  file_content?: string;
}

export interface SkillManageResult {
  success: boolean;
  skillName: string;
  action: string;
  error?: string;
  warning?: string;
  path?: string;
}

// ── Helpers ───────────────────────────────────────────────────────────

const NAME_RE = /^[a-z0-9-]+$/;
const DESCRIPTION_MAX_LENGTH = 60;
const SKILL_MD_FILENAME = 'SKILL.md';

const FILE_BLACKLIST_PATTERNS = [
  /\.env$/i,
  /credentials/i,
  /secret/i,
  /\.pem$/i,
  /\.key$/i,
  /password/i,
  /token/i,
];

// ── SkillManageTool ───────────────────────────────────────────────────

export class SkillManageTool {
  private skillsDir: string;
  private approvalGate: ApprovalGate;
  private skillIndex: SkillIndex;
  private approvalRequired: boolean;

  constructor(
    skillsDir?: string,
    approvalGate?: ApprovalGate,
    skillIndex?: SkillIndex,
    approvalRequired = true,
  ) {
    this.skillsDir = skillsDir
      ? resolve(skillsDir)
      : resolve(process.cwd(), '.agents', 'skills');
    this.approvalGate = approvalGate ?? new ApprovalGate();
    this.skillIndex = skillIndex ?? new SkillIndex();
    this.approvalRequired = approvalRequired;
  }

  // ── Execute ─────────────────────────────────────────────────────────

  async execute(input: SkillManageInput): Promise<SkillManageResult> {
    // 1. Validate name
    const nameError = this.validateName(input.name);
    if (nameError) {
      return this.error(input.name, input.action, nameError);
    }

    try {
      switch (input.action) {
        case 'create':
          return await this.handleCreate(input);
        case 'patch':
          return await this.handlePatch(input);
        case 'edit':
          return await this.handleEdit(input);
        case 'delete':
          return await this.handleDelete(input);
        case 'write_file':
          return await this.handleWriteFile(input);
        case 'remove_file':
          return await this.handleRemoveFile(input);
        default:
          return this.error(
            input.name,
            input.action,
            `Unknown action: ${input.action}`,
          );
      }
    } catch (err) {
      return this.error(
        input.name,
        input.action,
        err instanceof Error ? err.message : String(err),
      );
    }
  }

  // ── Leveled View ────────────────────────────────────────────────────

  /**
   * Progressive disclosure:
   *   Level 0: skillsList() → [{name, description, category}]
   *   Level 1: skillView(name) → full SKILL.md content
   *   Level 2: skillView(name, 'relative/path') → specific support file
   */
  async skillsList(): Promise<SkillIndexEntry[]> {
    await this.ensureIndexLoaded();
    return this.skillIndex.listAll();
  }

  async skillsListProgressive(): Promise<
    { name: string; description: string; category: string }[]
  > {
    await this.ensureIndexLoaded();
    return this.skillIndex.getProgressiveIndex();
  }

  async skillView(
    name: string,
    path?: string,
  ): Promise<string> {
    // Level 1: full SKILL.md
    const entry = await this.skillIndex.getEntry(name);
    if (!entry) {
      throw new Error(`Skill "${name}" not found in index.`);
    }

    if (!path) {
      return readFile(join(entry.path), 'utf-8');
    }

    // Level 2: specific support file relative to skill directory
    const skillDir = resolve(entry.path, '..');
    const targetPath = resolve(skillDir, path);

    // Ensure the path doesn't escape the skill directory (path traversal guard)
    if (!targetPath.startsWith(skillDir)) {
      throw new Error('Path traversal detected — access denied.');
    }

    return readFile(targetPath, 'utf-8');
  }

  // ── Action Handlers ─────────────────────────────────────────────────

  private async handleCreate(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name, content } = input;
    if (!content) {
      return this.error(name, 'create', 'content is required for create action');
    }

    // Check if skill already exists
    const existing = await this.skillIndex.getEntry(name);
    if (existing) {
      return this.error(
        name,
        'create',
        `Skill "${name}" already exists. Use 'patch' or 'edit' to modify.`,
      );
    }

    // Validate content
    const warnings = await this.validateSkillContent(name, content);

    // Check builtin name reservation
    if (this.isNameReserved(name)) {
      return this.error(
        name,
        'create',
        `Name "${name}" is reserved for builtin skills.`,
      );
    }

    // Determine category directory
    const category = input.category ?? 'custom';
    const skillDir = join(this.skillsDir, name);

    // Approval gate
    if (this.approvalRequired) {
      await this.approvalGate.stage({
        type: 'skill',
        action: 'create',
        target: name,
        content,
        gist: `Create new skill "${name}" in category "${category}"`,
        timestamp: new Date().toISOString(),
        origin: 'foreground',
      });
      return {
        success: true,
        skillName: name,
        action: 'create',
        warning: 'Staged for approval. Use ApprovalGate.approve() to finalize.',
        path: skillDir,
      };
    }

    // Execute creation
    await mkdir(skillDir, { recursive: true });
    await writeFile(join(skillDir, SKILL_MD_FILENAME), content, 'utf-8');

    // Rebuild index
    await this.skillIndex.rebuild(this.skillsDir);

    return {
      success: true,
      skillName: name,
      action: 'create',
      warning: warnings.length > 0 ? warnings.join('; ') : undefined,
      path: skillDir,
    };
  }

  private async handlePatch(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name, old_string, new_string } = input;
    if (!old_string || new_string === undefined) {
      return this.error(
        name,
        'patch',
        'old_string and new_string are required for patch action',
      );
    }

    // Check builtin
    const builtinError = await this.checkBuiltin(name);
    if (builtinError) return builtinError;

    const skillDir = join(this.skillsDir, name);
    const mdPath = join(skillDir, SKILL_MD_FILENAME);

    let currentContent: string;
    try {
      currentContent = await readFile(mdPath, 'utf-8');
    } catch {
      return this.error(name, 'patch', `SKILL.md not found for "${name}"`);
    }

    // Find old_string occurrences
    const occurrences = this.countOccurrences(currentContent, old_string);
    if (occurrences === 0) {
      return this.error(
        name,
        'patch',
        `old_string not found in "${name}/SKILL.md"`,
      );
    }
    if (occurrences > 1) {
      return this.error(
        name,
        'patch',
        `Found ${occurrences} matches for old_string. Provide more surrounding context for a unique match.`,
      );
    }

    const newContent = currentContent.replace(old_string, new_string);

    // Approval gate
    if (this.approvalRequired) {
      await this.approvalGate.stage({
        type: 'skill',
        action: 'patch',
        target: name,
        content: newContent,
        diff: this.generateDiff(currentContent, newContent),
        gist: `Patch "${name}": replace "${old_string.slice(0, 50)}..."`,
        timestamp: new Date().toISOString(),
        origin: 'foreground',
      });
      return {
        success: true,
        skillName: name,
        action: 'patch',
        warning: 'Staged for approval. Use ApprovalGate.approve() to finalize.',
        path: mdPath,
      };
    }

    // Execute patch
    await writeFile(mdPath, newContent, 'utf-8');
    await this.skillIndex.rebuild(this.skillsDir);

    return {
      success: true,
      skillName: name,
      action: 'patch',
      path: mdPath,
    };
  }

  private async handleEdit(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name, content } = input;
    if (!content) {
      return this.error(name, 'edit', 'content is required for edit action');
    }

    // Check builtin
    const builtinError = await this.checkBuiltin(name);
    if (builtinError) return builtinError;

    // Check skill exists
    const existing = await this.skillIndex.getEntry(name);
    if (!existing) {
      return this.error(
        name,
        'edit',
        `Skill "${name}" does not exist. Use 'create' to create new skills.`,
      );
    }

    // Validate content
    const warnings = await this.validateSkillContent(name, content);

    const skillDir = join(this.skillsDir, name);
    const mdPath = join(skillDir, SKILL_MD_FILENAME);

    // Read existing for diff
    let existingContent = '';
    try {
      existingContent = await readFile(mdPath, 'utf-8');
    } catch {
      // File doesn't exist yet, that's ok
    }

    // Approval gate
    if (this.approvalRequired) {
      await this.approvalGate.stage({
        type: 'skill',
        action: 'edit',
        target: name,
        content,
        diff: existingContent
          ? this.generateDiff(existingContent, content)
          : undefined,
        gist: `Full rewrite of "${name}"`,
        timestamp: new Date().toISOString(),
        origin: 'foreground',
      });
      return {
        success: true,
        skillName: name,
        action: 'edit',
        warning: 'Staged for approval. Use ApprovalGate.approve() to finalize.',
        path: mdPath,
      };
    }

    // Execute edit
    await mkdir(skillDir, { recursive: true });
    await writeFile(mdPath, content, 'utf-8');
    await this.skillIndex.rebuild(this.skillsDir);

    return {
      success: true,
      skillName: name,
      action: 'edit',
      warning: warnings.length > 0 ? warnings.join('; ') : undefined,
      path: mdPath,
    };
  }

  private async handleDelete(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name } = input;

    // Check builtin
    const builtinError = await this.checkBuiltin(name);
    if (builtinError) return builtinError;

    const skillDir = join(this.skillsDir, name);

    // Check exists
    try {
      await readdir(skillDir);
    } catch {
      return this.error(name, 'delete', `Skill directory not found for "${name}"`);
    }

    // Approval gate
    if (this.approvalRequired) {
      await this.approvalGate.stage({
        type: 'skill',
        action: 'delete',
        target: name,
        content: '',
        gist: `Delete skill "${name}" and all its files`,
        timestamp: new Date().toISOString(),
        origin: 'foreground',
      });
      return {
        success: true,
        skillName: name,
        action: 'delete',
        warning: 'Staged for approval. Use ApprovalGate.approve() to finalize.',
        path: skillDir,
      };
    }

    // Execute deletion — remove SKILL.md and empty dir
    const mdPath = join(skillDir, SKILL_MD_FILENAME);
    try {
      await unlink(mdPath);
    } catch {
      // SKILL.md doesn't exist, continue
    }

    // Remove remaining files
    const remaining = await readdir(skillDir);
    for (const file of remaining) {
      await unlink(join(skillDir, file));
    }

    await this.skillIndex.rebuild(this.skillsDir);

    return {
      success: true,
      skillName: name,
      action: 'delete',
      path: skillDir,
    };
  }

  private async handleWriteFile(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name, file_path, file_content } = input;
    if (!file_path) {
      return this.error(name, 'write_file', 'file_path is required');
    }
    if (file_content === undefined) {
      return this.error(name, 'write_file', 'file_content is required');
    }

    // Security: check file blacklist
    const blacklisted = FILE_BLACKLIST_PATTERNS.some((p) =>
      p.test(file_path),
    );
    if (blacklisted) {
      return this.error(
        name,
        'write_file',
        `File "${file_path}" matches a security blacklist pattern.`,
      );
    }

    const skillDir = join(this.skillsDir, name);
    const targetPath = resolve(skillDir, file_path);

    // Path traversal guard
    if (!targetPath.startsWith(skillDir)) {
      return this.error(
        name,
        'write_file',
        'Path traversal detected — access denied.',
      );
    }

    await mkdir(skillDir, { recursive: true });
    await writeFile(targetPath, file_content, 'utf-8');

    return {
      success: true,
      skillName: name,
      action: 'write_file',
      path: targetPath,
    };
  }

  private async handleRemoveFile(
    input: SkillManageInput,
  ): Promise<SkillManageResult> {
    const { name, file_path } = input;
    if (!file_path) {
      return this.error(name, 'remove_file', 'file_path is required');
    }

    const skillDir = join(this.skillsDir, name);
    const targetPath = resolve(skillDir, file_path);

    // Path traversal guard — also don't allow removing SKILL.md
    if (!targetPath.startsWith(skillDir)) {
      return this.error(
        name,
        'remove_file',
        'Path traversal detected — access denied.',
      );
    }

    if (basename(targetPath) === SKILL_MD_FILENAME) {
      return this.error(
        name,
        'remove_file',
        'Cannot remove SKILL.md directly. Use delete action to remove the entire skill.',
      );
    }

    try {
      await unlink(targetPath);
    } catch (err) {
      return this.error(
        name,
        'remove_file',
        `Failed to remove file: ${err instanceof Error ? err.message : String(err)}`,
      );
    }

    return {
      success: true,
      skillName: name,
      action: 'remove_file',
      path: targetPath,
    };
  }

  // ── Validation ──────────────────────────────────────────────────────

  private validateName(name: string): string | null {
    if (!name || typeof name !== 'string') {
      return 'Skill name is required and must be a string.';
    }
    if (!NAME_RE.test(name)) {
      return 'Skill name must be kebab-case (lowercase letters, numbers, hyphens).';
    }
    if (name.length < 2 || name.length > 64) {
      return 'Skill name must be between 2 and 64 characters.';
    }
    return null;
  }

  async validateSkillContent(
    name: string,
    content: string,
  ): Promise<string[]> {
    const warnings: string[] = [];

    // Check frontmatter exists
    if (!content.startsWith('---')) {
      warnings.push('Content does not start with valid YAML frontmatter (---).');
      return warnings;
    }

    // Extract description from frontmatter
    const descMatch = content.match(/^description:\s*(.+)$/m);
    if (descMatch) {
      const desc = descMatch[1].trim();
      if (desc.length > DESCRIPTION_MAX_LENGTH) {
        warnings.push(
          `Description is ${desc.length} characters (max ${DESCRIPTION_MAX_LENGTH}). Consider shortening.`,
        );
      }
    } else {
      warnings.push('No description field found in frontmatter.');
    }

    // Check for dangerously executable patterns
    const dangerousPatterns = [
      /`\s*rm\s+-rf\s+\//,
      /`\s*chmod\s+777/,
      /eval\s*\(/,
      /exec\s*\(/,
      /child_process/,
      /process\.env/,
    ];

    for (const pattern of dangerousPatterns) {
      if (pattern.test(content)) {
        warnings.push(
          `Potentially dangerous pattern detected: ${pattern}`,
        );
      }
    }

    // Warn if name in frontmatter doesn't match
    const nameMatch = content.match(/^name:\s*(.+)$/m);
    if (nameMatch && nameMatch[1].trim() !== name) {
      warnings.push(
        `Frontmatter name ("${nameMatch[1].trim()}") differs from file name ("${name}").`,
      );
    }

    return warnings;
  }

  private async checkBuiltin(
    name: string,
  ): Promise<SkillManageResult | null> {
    const entry = await this.skillIndex.getEntry(name);
    if (entry?.builtin) {
      return this.error(
        name,
        'modify',
        `"${name}" is a builtin skill and cannot be modified.`,
      );
    }
    return null;
  }

  private isNameReserved(name: string): boolean {
    const reserved = new Set([
      'alien-engineering',
      'alien-design',
      'alien-medical',
      'alien-performance',
      'alien-security',
      'skill-manage',
      'memory-manage',
      'antigravity-orchestrator',
    ]);
    return reserved.has(name);
  }

  // ── Utilities ───────────────────────────────────────────────────────

  private countOccurrences(content: string, substr: string): number {
    let count = 0;
    let idx = 0;
    while (true) {
      idx = content.indexOf(substr, idx);
      if (idx === -1) break;
      count++;
      idx += substr.length;
    }
    return count;
  }

  private generateDiff(oldContent: string, newContent: string): string {
    if (oldContent === newContent) return '';

    const oldLines = oldContent.split('\n');
    const newLines = newContent.split('\n');
    const diff: string[] = [];

    const maxLen = Math.max(oldLines.length, newLines.length);
    for (let i = 0; i < maxLen; i++) {
      if (oldLines[i] !== newLines[i]) {
        if (oldLines[i] !== undefined) {
          diff.push(`- ${oldLines[i]}`);
        }
        if (newLines[i] !== undefined) {
          diff.push(`+ ${newLines[i]}`);
        }
      }
    }

    return diff.slice(0, 50).join('\n'); // Limit diff to 50 lines
  }

  private error(
    skillName: string,
    action: string,
    error: string,
  ): SkillManageResult {
    return {
      success: false,
      skillName,
      action,
      error,
    };
  }

  private async ensureIndexLoaded(): Promise<void> {
    try {
      await this.skillIndex.listAll();
    } catch {
      await this.skillIndex.rebuild(this.skillsDir);
    }
  }

  // ── Approve Pending ─────────────────────────────────────────────────

  async approvePending(id: string): Promise<boolean> {
    return this.approvalGate.approve(id);
  }

  async rejectPending(id: string): Promise<boolean> {
    return this.approvalGate.reject(id);
  }

  async listPendingApprovals(): Promise<PendingWrite[]> {
    return this.approvalGate.listPending();
  }
}
