#!/usr/bin/env node

/**
 * 格式化工具模块
 */
import chalk from 'chalk';

/**
 * 警报严重程度对应的颜色
 */
export const SeverityColors = {
  low: chalk.green,
  medium: chalk.yellow,
  high: chalk.red,
  critical: chalk.magenta
};

/**
 * 警报类型对应的颜色
 */
export const AlertTypeColors = {
  impossible_speed: chalk.red,
  batch_scan: chalk.yellow,
  suspicious_pattern: chalk.blue
};

/**
 * 格式化警报输出
 */
export function formatAlert(alert: {
  nurse_id: string;
  dept_name: string;
  alert_type: string;
  severity: string;
  evidence: Record<string, unknown>;
  details: string;
}): string {
  const severityColor = SeverityColors[alert.severity as keyof typeof SeverityColors] || chalk.white;
  const alertTypeColor = AlertTypeColors[alert.alert_type as keyof typeof AlertTypeColors] || chalk.white;

  const lines = [
    chalk.bold('\n⚠️  假执行警报'),
    '─'.repeat(50),
    `护士ID: ${chalk.cyan(alert.nurse_id)}`,
    `科室: ${chalk.cyan(alert.dept_name)}`,
    `类型: ${alertTypeColor(alert.alert_type)}`,
    `严重程度: ${severityColor(alert.severity.toUpperCase())}`,
    `详情: ${alert.details}`,
  ];

  if (alert.evidence && Object.keys(alert.evidence).length > 0) {
    lines.push(chalk.dim('证据:'));
    for (const [key, value] of Object.entries(alert.evidence)) {
      lines.push(chalk.dim(`  ${key}: ${value}`));
    }
  }

  return lines.join('\n');
}

/**
 * 格式化表格头
 */
export function formatTableHeader(headers: string[]): string {
  return headers.map(h => chalk.bold(h)).join(' | ');
}

/**
 * 格式化表格行
 */
export function formatTableRow(cells: (string | number)[], colors?: Array<typeof chalk.green>): string {
  return cells.map((cell, i) => {
    const color = colors?.[i] || chalk.white;
    return color(String(cell));
  }).join(' | ');
}

/**
 * 格式化进度条
 */
export function formatProgress(current: number, total: number, label?: string): string {
  const width = 30;
  const percentage = Math.round((current / total) * 100);
  const filled = Math.round((current / total) * width);
  const empty = width - filled;

  const bar = '█'.repeat(filled) + '░'.repeat(empty);
  const labelPart = label ? ` ${label}` : '';

  return `${chalk.blue(bar)} ${percentage}%${labelPart}`;
}

/**
 * 格式化错误信息
 */
export function formatError(error: Error | string): string {
  if (typeof error === 'string') {
    return chalk.red(`❌ 错误: ${error}`);
  }
  return chalk.red(`❌ 错误: ${error.message}`);
}

/**
 * 格式化成功信息
 */
export function formatSuccess(message: string): string {
  return chalk.green(`✅ ${message}`);
}

/**
 * 格式化警告信息
 */
export function formatWarning(message: string): string {
  return chalk.yellow(`⚠️  警告: ${message}`);
}

/**
 * 格式化信息
 */
export function formatInfo(message: string): string {
  return chalk.blue(`ℹ️  ${message}`);
}

/**
 * 打印分隔线
 */
export function printDivider(): void {
  console.log(chalk.dim('─'.repeat(50)));
}