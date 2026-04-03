-- 数据库：trade_agent
-- 用途：初始化 review 模块四表结构，分别存储标准化成交事实、完整交易结果、交易过程语义以及动作与成交的映射关系。
CREATE DATABASE IF NOT EXISTS `trade_agent`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `trade_agent`;

-- 为保证本地结构与最新设计一致，初始化前先删除旧表。
DROP TABLE IF EXISTS `completed_trade_fills`;
DROP TABLE IF EXISTS `trade_leg_fills`;
DROP TABLE IF EXISTS `trade_legs`;
DROP TABLE IF EXISTS `completed_trades`;
DROP TABLE IF EXISTS `trade_fills`;

CREATE TABLE IF NOT EXISTS `trade_fills` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键，自增ID',
  `trade_id` VARCHAR(128) NOT NULL COMMENT '交易所成交ID',
  `order_id` VARCHAR(128) NULL COMMENT '交易所订单ID',
  `symbol` VARCHAR(64) NOT NULL COMMENT '交易对，如 BTC/USDT',
  `side` VARCHAR(16) NOT NULL COMMENT '成交方向，统一为 BUY 或 SELL',
  `position_side` VARCHAR(16) NOT NULL COMMENT '仓位方向，统一为 LONG、SHORT 或 BOTH',
  `price` DECIMAL(24, 8) NOT NULL COMMENT '成交价格',
  `qty` DECIMAL(24, 8) NOT NULL COMMENT '成交数量，绝对值',
  `signed_qty` DECIMAL(24, 8) NOT NULL COMMENT '带方向成交数量，BUY 为正，SELL 为负',
  `quote_qty` DECIMAL(24, 8) NOT NULL COMMENT '计价币成交额',
  `realized_pnl` DECIMAL(24, 8) NOT NULL COMMENT '该笔成交对应的已实现盈亏',
  `fee` DECIMAL(24, 8) NOT NULL COMMENT '手续费数值',
  `fee_asset` VARCHAR(32) NULL COMMENT '手续费币种',
  `time_ms` BIGINT NOT NULL COMMENT '成交时间戳，毫秒',
  `executed_at` DATETIME(6) NOT NULL COMMENT '标准化成交时间，UTC',
  `is_buyer` BOOLEAN NULL COMMENT '是否为买方成交',
  `is_maker` BOOLEAN NULL COMMENT '是否为挂单成交',
  `raw_json` JSON NOT NULL COMMENT '原始成交或标准化快照JSON',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT '入库时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_trade_fills_symbol_trade_id` (`symbol`, `trade_id`),
  KEY `idx_trade_fills_executed_at` (`executed_at`),
  KEY `idx_trade_fills_symbol_position_time` (`symbol`, `position_side`, `executed_at`)
) COMMENT='Review模块标准化成交事实表';

CREATE TABLE IF NOT EXISTS `completed_trades` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键，自增ID',
  `completed_trade_id` VARCHAR(191) NOT NULL COMMENT '完整交易内部稳定标识',
  `symbol` VARCHAR(64) NOT NULL COMMENT '交易对，如 BTC/USDT',
  `position_side` VARCHAR(16) NOT NULL COMMENT '仓位方向，LONG、SHORT 或 BOTH',
  `open_time` DATETIME(6) NOT NULL COMMENT '开仓时间',
  `close_time` DATETIME(6) NOT NULL COMMENT '平仓时间',
  `duration_seconds` BIGINT NOT NULL COMMENT '持仓时长，单位秒',
  `closed_qty` DECIMAL(24, 8) NOT NULL COMMENT '该笔完整交易闭环数量',
  `open_avg_price` DECIMAL(24, 8) NOT NULL COMMENT '平均开仓价',
  `close_avg_price` DECIMAL(24, 8) NOT NULL COMMENT '平均平仓价',
  `realized_pnl` DECIMAL(24, 8) NOT NULL COMMENT '累计已实现盈亏',
  `total_fee` DECIMAL(24, 8) NOT NULL COMMENT '累计手续费',
  `net_pnl` DECIMAL(24, 8) NOT NULL COMMENT '净盈亏，等于 realized_pnl 减 total_fee',
  `fills_count` INT NOT NULL COMMENT '组成该完整交易的成交条数',
  `legs_count` INT NOT NULL DEFAULT 0 COMMENT '组成该完整交易的动作条数',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT '入库时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_completed_trades_trade_id` (`completed_trade_id`),
  KEY `idx_completed_trades_symbol_position_time` (`symbol`, `position_side`, `close_time`),
  KEY `idx_completed_trades_close_time` (`close_time`)
) COMMENT='Review模块完整交易结果表';

CREATE TABLE IF NOT EXISTS `trade_legs` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键，自增ID',
  `trade_leg_id` VARCHAR(191) NOT NULL COMMENT '交易动作内部稳定标识',
  `completed_trade_id` VARCHAR(191) NOT NULL COMMENT '所属完整交易ID',
  `action_type` VARCHAR(16) NOT NULL COMMENT '动作类型，OPEN、ADD、REDUCE 或 CLOSE',
  `symbol` VARCHAR(64) NOT NULL COMMENT '交易对，如 BTC/USDT',
  `position_side` VARCHAR(16) NOT NULL COMMENT '仓位方向，LONG、SHORT 或 BOTH',
  `executed_at` DATETIME(6) NOT NULL COMMENT '该动作的执行时间',
  `qty` DECIMAL(24, 8) NOT NULL COMMENT '该动作对应数量，绝对值',
  `avg_price` DECIMAL(24, 8) NOT NULL COMMENT '该动作的平均成交价',
  `realized_pnl` DECIMAL(24, 8) NOT NULL COMMENT '该动作累计已实现盈亏',
  `total_fee` DECIMAL(24, 8) NOT NULL COMMENT '该动作累计手续费',
  `sequence` INT NOT NULL COMMENT '该动作在完整交易中的顺序，从1开始',
  `fills_count` INT NOT NULL DEFAULT 0 COMMENT '组成该动作的成交条数',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT '入库时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_trade_legs_leg_id` (`trade_leg_id`),
  UNIQUE KEY `uq_trade_legs_trade_sequence` (`completed_trade_id`, `sequence`),
  KEY `idx_trade_legs_trade_id` (`completed_trade_id`),
  KEY `idx_trade_legs_trade_time` (`completed_trade_id`, `executed_at`)
) COMMENT='Review模块交易过程语义表';

CREATE TABLE IF NOT EXISTS `trade_leg_fills` (
  `id` BIGINT NOT NULL AUTO_INCREMENT COMMENT '主键，自增ID',
  `trade_leg_id` VARCHAR(191) NOT NULL COMMENT '交易动作内部稳定标识',
  `fill_id` BIGINT NOT NULL COMMENT '成交事实表ID，对应 trade_fills.id',
  `fill_sequence` INT NOT NULL COMMENT '该成交在动作中的顺序，从1开始',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) COMMENT '入库时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_trade_leg_fills_leg_fill` (`trade_leg_id`, `fill_id`),
  UNIQUE KEY `uq_trade_leg_fills_leg_sequence` (`trade_leg_id`, `fill_sequence`),
  KEY `idx_trade_leg_fills_leg_id` (`trade_leg_id`),
  KEY `idx_trade_leg_fills_fill_id` (`fill_id`)
) COMMENT='Review模块交易动作与成交事实映射表';
