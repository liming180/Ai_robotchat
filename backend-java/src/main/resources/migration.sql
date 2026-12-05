-- ============================================================
-- 增量迁移脚本（针对已存在的库）
-- schema.sql 用的是 CREATE TABLE IF NOT EXISTS，老库不会自动加列，
-- 升级既有环境时手动执行本文件。
-- 用法：mysql -uroot -p ai_companion < migration.sql
-- ============================================================

USE ai_companion;

-- 2026-11-12 P0-7：message 表新增 images 列（存图片 URL 的 JSON 数组字符串）
-- MySQL 8.0 不支持 ADD COLUMN IF NOT EXISTS，若已存在会报 1060，可忽略。
-- ⚠ 本行在已升级过的库上会报 1060，mysql CLI 默认遇错即中断，**后续语句不会执行**。
--   执行方式二选一：
--     a) mysql ... --force < migration.sql   （遇错继续，推荐）
--     b) 只执行本次需要的语句，跳过已应用的旧语句
ALTER TABLE message ADD COLUMN images TEXT NULL AFTER content;

-- 2026-11-16 任务十一：笔记功能建表（新建 note 表，含级联删除所需的复合索引）
CREATE TABLE IF NOT EXISTS note (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL,
    companion_id VARCHAR(36) NOT NULL,
    content TEXT NOT NULL,
    tags VARCHAR(500),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted TINYINT(1) NOT NULL DEFAULT 0,
    KEY idx_note_user_updated (user_id, updated_at),
    KEY idx_note_companion_deleted (companion_id, deleted)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2026-11-17 任务十二：笔记对齐设计稿
--   (1) conversation_id：来源会话。非空 = 从对话「存为笔记」，为空 = 手动写的。
--       以此区分来源，不新增 origin 列。不加外键（与仓库其余表口径一致，靠应用层校验）。
--   (2) companion_id 去 NOT NULL：手动笔记允许「不关联」。
--       NoteMapper.logicDeleteByCompanionId 是 WHERE companion_id=#{id}，NULL 天然不匹配，
--       不关联的笔记不会随任何伴侣删除被误删，行为正确。
-- ⚠ 若库已升级过，第一条会报 1060（Duplicate column）、第二条可能报 1060/无变化，
--   用 --force 继续执行即可；见文件头说明。
ALTER TABLE note ADD COLUMN conversation_id VARCHAR(36) NULL AFTER companion_id;
ALTER TABLE note MODIFY COLUMN companion_id VARCHAR(36) NULL;

-- ============================================================
-- 2026-12-05：上传图片 URL 去主机名（同源反代改造）
--
-- 背景：app.upload.base-url 从 http://localhost:8081 改为空串，
--       新写入的图片地址一律是相对路径 /uploads/yyyy-MM/xxx.jpg，
--       浏览器按当前 origin 解析，因此本机 / 局域网 / 公网都不用改配置重打包。
--       历史数据里的绝对地址必须一并清掉，否则换域名访问时图片会指向
--       访问者自己的本机（localhost），直接破图。
--
-- 影响面：message.images（JSON 数组字符串）、companion.avatar、`user`.avatar。
-- 处理：只剥 http://localhost:8081 / http://localhost:8080 / http://127.0.0.1:8081
--       这几种历史开发地址，外部 CDN 地址（dicebear 等）不受影响。
--
-- 用法：mysql -uroot -p ai_companion < migration.sql --force
--   （--force 是因为前面几条 ALTER 在已升级的库上会报 1060，见文件头说明）
--   重复执行安全：REPLACE 找不到匹配串时返回原值，不影响行数统计口径。
-- ============================================================

UPDATE message
   SET images = REPLACE(images, 'http://localhost:8081', '')
 WHERE images LIKE '%http://localhost:8081%';

UPDATE message
   SET images = REPLACE(images, 'http://localhost:8080', '')
 WHERE images LIKE '%http://localhost:8080%';

UPDATE message
   SET images = REPLACE(images, 'http://127.0.0.1:8081', '')
 WHERE images LIKE '%http://127.0.0.1:8081%';

UPDATE companion
   SET avatar = REPLACE(avatar, 'http://localhost:8081', '')
 WHERE avatar LIKE '%http://localhost:8081%';

UPDATE companion
   SET avatar = REPLACE(avatar, 'http://localhost:8080', '')
 WHERE avatar LIKE '%http://localhost:8080%';

UPDATE companion
   SET avatar = REPLACE(avatar, 'http://127.0.0.1:8081', '')
 WHERE avatar LIKE '%http://127.0.0.1:8081%';

-- user 是 MySQL 保留字，必须加反引号
UPDATE `user`
   SET avatar = REPLACE(avatar, 'http://localhost:8081', '')
 WHERE avatar LIKE '%http://localhost:8081%';

UPDATE `user`
   SET avatar = REPLACE(avatar, 'http://localhost:8080', '')
 WHERE avatar LIKE '%http://localhost:8080%';

UPDATE `user`
   SET avatar = REPLACE(avatar, 'http://127.0.0.1:8081', '')
 WHERE avatar LIKE '%http://127.0.0.1:8081%';

-- 验收：三条都应返回 0
SELECT
  (SELECT COUNT(*) FROM message   WHERE images LIKE '%localhost:808%') AS msg_left,
  (SELECT COUNT(*) FROM companion WHERE avatar  LIKE '%localhost:808%') AS companion_left,
  (SELECT COUNT(*) FROM `user`    WHERE avatar  LIKE '%localhost:808%') AS user_left;
