#!/usr/bin/env node

/**
 * 报告生成命令 - 基于已有检测结果生成报告
 */
import { Command } from 'commander';
import { spawn } from 'child_process';
import chalk from 'chalk';
import path from 'path';
import fs from 'fs';

export function createReportCommand(): Command {
  const reportCommand = new Command('report');

  reportCommand
    .description('生成报告')
    .option('-d, --data-path <path>', '数据文件路径 (CSV 或 JSON)')
    .option('-o, --output-dir <path>', '输出目录', 'report_output')
    .option('-f, --format <format>', '报告格式 (cli/html/both)', 'both')
    .option('-t, --template <template>', 'HTML 报告模板')
    .action((options) => {
      const dataPath = options.dataPath;
      const outputDir = options.outputDir || 'report_output';
      const format = options.format || 'both';
      const template = options.template;

      // 如果没有指定数据文件，则尝试使用默认的模拟数据
      const actualDataPath = dataPath || path.join('data', 'sample_mixed.csv');

      if (!fs.existsSync(actualDataPath)) {
        console.error(chalk.red(`错误: 数据文件不存在: ${actualDataPath}`));
        console.log(chalk.yellow('提示: 可以使用 "nursing-barcode-detector sample" 生成模拟数据'));
        process.exit(1);
      }

      // 确保输出目录存在
      if (!fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
      }

      // 获取 Python 脚本路径
      const projectRoot = path.resolve(__dirname, '../..');
      const pythonScript = path.join(projectRoot, 'src', 'main.py');

      console.log(chalk.blue('开始生成报告...'));
      console.log(chalk.gray(`数据文件: ${actualDataPath}`));
      console.log(chalk.gray(`输出目录: ${outputDir}`));
      console.log(chalk.gray(`格式: ${format}`));
      console.log();

      // 构建参数
      const pythonArgs: string[] = [
        pythonScript,
        '--data-path', actualDataPath,
        '--output-dir', outputDir,
        '--format', format
      ];

      if (template) {
        pythonArgs.push('--template', template);
      }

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
          console.log(chalk.green('\n报告生成完成!'));
          if (format === 'html' || format === 'both') {
            console.log(chalk.blue(`HTML 报告已生成到: ${outputDir}`));
          }
        } else {
          console.error(chalk.red(`\n报告生成失败，退出码: ${code}`));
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

  return reportCommand;
}