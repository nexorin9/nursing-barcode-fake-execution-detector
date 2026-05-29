#!/usr/bin/env node

/**
 * 检测命令 - 调用 Python 核心引擎检测假执行
 */
import { Command } from 'commander';
import { spawn } from 'child_process';
import chalk from 'chalk';
import path from 'path';
import fs from 'fs';

export function createDetectCommand(): Command {
  const detectCommand = new Command('detect');

  detectCommand
    .description('检测假执行模式')
    .option('-d, --data-path <path>', '数据文件路径 (CSV 或 JSON)')
    .option('-o, --output-dir <path>', '输出目录', 'report_output')
    .option('-f, --format <format>', '输出格式 (cli/html/both)', 'both')
    .option('-c, --config <path>', '配置文件路径')
    .action((options) => {
      const dataPath = options.dataPath;
      const outputDir = options.outputDir || 'report_output';
      const format = options.format || 'both';
      const configPath = options.config;

      // 验证数据文件路径
      if (!dataPath) {
        console.error(chalk.red('错误: 必须指定数据文件路径 (--data-path)'));
        process.exit(1);
      }

      if (!fs.existsSync(dataPath)) {
        console.error(chalk.red(`错误: 数据文件不存在: ${dataPath}`));
        process.exit(1);
      }

      // 确保输出目录存在
      if (!fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
      }

      // 获取 Python 脚本路径
      const projectRoot = path.resolve(__dirname, '../..');
      const pythonScript = path.join(projectRoot, 'src', 'main.py');

      if (!fs.existsSync(pythonScript)) {
        console.error(chalk.red(`错误: Python 主脚本不存在: ${pythonScript}`));
        process.exit(1);
      }

      // 构建 Python 命令参数
      const pythonArgs: string[] = [pythonScript];

      if (dataPath) {
        pythonArgs.push('--data-path', dataPath);
      }
      if (outputDir) {
        pythonArgs.push('--output-dir', outputDir);
      }
      if (format) {
        pythonArgs.push('--format', format);
      }
      if (configPath) {
        pythonArgs.push('--config', configPath);
      }

      console.log(chalk.blue('开始检测假执行...'));
      console.log(chalk.gray(`数据文件: ${dataPath}`));
      console.log(chalk.gray(`输出目录: ${outputDir}`));
      console.log(chalk.gray(`格式: ${format}`));
      console.log();

      // 调用 Python 主脚本
      const pythonProcess = spawn('python', pythonArgs, {
        cwd: projectRoot,
        stdio: ['inherit', 'pipe', 'pipe']
      });

      let stdoutData = '';
      let stderrData = '';

      pythonProcess.stdout?.on('data', (data) => {
        const text = data.toString();
        stdoutData += text;
        process.stdout.write(text);
      });

      pythonProcess.stderr?.on('data', (data) => {
        const text = data.toString();
        stderrData += text;
        process.stderr.write(chalk.red(text));
      });

      pythonProcess.on('close', (code) => {
        if (code === 0) {
          console.log(chalk.green('\n检测完成!'));
          if (format === 'html' || format === 'both') {
            console.log(chalk.blue(`HTML 报告已生成到: ${outputDir}`));
          }
        } else {
          console.error(chalk.red(`\n检测失败，退出码: ${code}`));
          if (stderrData) {
            console.error(chalk.red(stderrData));
          }
          process.exit(code || 1);
        }
      });

      pythonProcess.on('error', (err) => {
        console.error(chalk.red(`启动 Python 进程失败: ${err.message}`));
        process.exit(1);
      });
    });

  return detectCommand;
}