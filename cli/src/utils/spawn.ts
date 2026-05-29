#!/usr/bin/env node

/**
 * 进程调用工具
 */
import { spawn, ChildProcess } from 'child_process';
import chalk from 'chalk';

export interface RunPythonScriptOptions {
  scriptPath: string;
  args?: string[];
  cwd?: string;
  onStdout?: (data: string) => void;
  onStderr?: (data: string) => void;
}

/**
 * 运行 Python 脚本的Promise版本
 */
export function runPythonScript(options: RunPythonScriptOptions): Promise<number> {
  return new Promise((resolve, reject) => {
    const { scriptPath, args = [], cwd = process.cwd(), onStdout, onStderr } = options;

    console.log(chalk.gray(`执行: python ${scriptPath} ${args.join(' ')}`));

    const pythonProcess: ChildProcess = spawn('python', [scriptPath, ...args], {
      cwd,
      stdio: ['inherit', 'pipe', 'pipe']
    });

    pythonProcess.stdout?.on('data', (data) => {
      const text = data.toString();
      if (onStdout) {
        onStdout(text);
      }
    });

    pythonProcess.stderr?.on('data', (data) => {
      const text = data.toString();
      if (onStderr) {
        onStderr(text);
      }
    });

    pythonProcess.on('close', (code) => {
      resolve(code || 0);
    });

    pythonProcess.on('error', (err) => {
      reject(err);
    });
  });
}

/**
 * 同步运行命令（用于简单场景）
 */
export function runCommand(command: string, args: string[], cwd?: string): Promise<string> {
  return new Promise((resolve, reject) => {
    let stdout = '';
    let stderr = '';

    const proc = spawn(command, args, { cwd, stdio: ['inherit', 'pipe', 'pipe'] });

    proc.stdout?.on('data', (data) => {
      stdout += data.toString();
    });

    proc.stderr?.on('data', (data) => {
      stderr += data.toString();
    });

    proc.on('close', (code) => {
      if (code === 0) {
        resolve(stdout);
      } else {
        reject(new Error(`命令执行失败: ${command} ${args.join(' ')}\n${stderr}`));
      }
    });

    proc.on('error', (err) => {
      reject(err);
    });
  });
}