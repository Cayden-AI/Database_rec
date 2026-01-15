-- 创建数据库（若不存在）
CREATE DATABASE IF NOT EXISTS douban_recommend 
DEFAULT CHARSET utf8mb4 
COLLATE utf8mb4_unicode_ci;

-- 使用该数据库
USE douban_recommend;

-- 创建用户表
DROP TABLE IF EXISTS `user`;
CREATE TABLE `user` (
    `user_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_name` VARCHAR(50) UNIQUE NOT NULL,
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建电影表
DROP TABLE IF EXISTS `movie`;
CREATE TABLE `movie` (
    `movie_id` VARCHAR(20) PRIMARY KEY,
    `movie_name` VARCHAR(100) NOT NULL,
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 创建评分表（核心关联表）
DROP TABLE IF EXISTS `rating`;
CREATE TABLE `rating` (
    `rating_id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `movie_id` VARCHAR(20) NOT NULL,
    `rating_score` TINYINT NOT NULL,
    `rating_time` DATE NOT NULL,
    `create_time` DATETIME DEFAULT CURRENT_TIMESTAMP,
    -- 外键关联
    FOREIGN KEY (`user_id`) REFERENCES `user`(`user_id`),
    FOREIGN KEY (`movie_id`) REFERENCES `movie`(`movie_id`),
    -- 唯一约束：同一用户对同一电影只能有一条评分
    UNIQUE KEY `uk_user_movie` (`user_id`, `movie_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 提示建表成功
SELECT '✅ 所有表创建成功！' AS result;