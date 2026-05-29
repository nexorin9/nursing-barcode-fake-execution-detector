#!/usr/bin/env node

/**
 * 护理条码执行闭环假执行检测引擎 CLI
 * 主入口文件
 */
import { Command } from 'commander';
import chalk from 'chalk';
import { createDetectCommand } from './commands/detect';
import { createSampleCommand } from './commands/sample';
import { createReportCommand } from './commands/report';

const program = new Command();

program
  .name('nursing-barcode-detector')
  .description('护理条码执行闭环假执行检测引擎 CLI\n用于检测护理条码执行中的假执行模式，保护患者安全。')
  .version('1.0.0');

// 全局选项
program
  .option('-v, --verbose', '显示详细调试信息')
  .hook('preAction', (thisCommand) => {
    const opts = thisCommand.opts();
    if (opts.verbose) {
      console.log(chalk.gray('[DEBUG] 启用详细输出模式'));
    }
  });

// 注册子命令
program.addCommand(createDetectCommand());
program.addCommand(createSampleCommand());
program.addCommand(createReportCommand());

// 默认命令
program.action(() => {
  program.help();
});

// 错误处理
program.on('command:*', () => {
  console.error(chalk.red(`错误: 无效的命令 ${program.args.join(' ')}`));
  console.log(chalk.yellow('使用 --help 查看可用命令'));
  process.exit(1);
});

program.parse(process.argv);