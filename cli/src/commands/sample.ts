#!/usr/bin/env node

/**
 * 生成模拟数据命令
 */
import { Command } from 'commander';
import { spawn } from 'child_process';
import chalk from 'chalk';
import path from 'path';
import fs from 'fs';

export function createSampleCommand(): Command {
  const sampleCommand = new Command('sample');

  sampleCommand
    .description('生成模拟数据')
    .option('-o, --output-dir <path>', '输出目录', 'data')
    .option('-n, --normal-count <count>', '正常记录数量', '1000')
    .option('-f, --fake-count <count>', '假执行记录数量', '200')
    .option('-s, --seed <seed>', '随机种子', '42')
    .action((options) => {
      const outputDir = options.outputDir || 'data';
      const normalCount = options.normalCount || '1000';
      const fakeCount = options.fakeCount || '200';
      const seed = options.seed || '42';

      // 确保输出目录存在
      if (!fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
      }

      // 获取 Python 脚本路径
      const projectRoot = path.resolve(__dirname, '../..');
      const simulatorScript = path.join(projectRoot, 'src', 'data', 'simulator.py');

      if (!fs.existsSync(simulatorScript)) {
        console.error(chalk.red(`错误: 模拟数据生成器不存在: ${simulatorScript}`));
        process.exit(1);
      }

      console.log(chalk.blue('开始生成模拟数据...'));
      console.log(chalk.gray(`输出目录: ${outputDir}`));
      console.log(chalk.gray(`正常记录数: ${normalCount}`));
      console.log(chalk.gray(`假执行记录数: ${fakeCount}`));
      console.log(chalk.gray(`随机种子: ${seed}`));
      console.log();

      // 调用 Python 模拟数据生成器
      const pythonProcess = spawn('python', [
        simulatorScript,
        '--output-dir', outputDir,
        '--normal-count', normalCount,
        '--fake-count', fakeCount,
        '--seed', seed
      ], {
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
          console.log(chalk.green('\n模拟数据生成完成!'));
          console.log(chalk.blue(`数据文件已保存到: ${outputDir}`));
        } else {
          console.error(chalk.red(`\n生成失败，退出码: ${code}`));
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

  return sampleCommand;
}