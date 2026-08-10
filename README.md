# astrbot_JMcomic

AstrBot 插件：禁漫天堂（JM）漫画下载，通过指令输入车号即可下载本子并自动导出 PDF 发送到聊天。

## 功能特性

- 通过 `/JM <车号>` 指令下载指定本子
- 下载完成后自动导出为 PDF 并发送到 QQ
- 支持从 `cookies.txt` 读取站点凭证（避免 YAML 特殊字符问题）
- 可选自定义 `option.yml` 配置
- 后台线程池下载，不阻塞消息响应

## 安装

1. 在 AstrBot 中安装本插件（从 GitHub 仓库安装）。
2. 安装依赖：

```bash
pip install -r requirements.txt
```

依赖仅两个：`jmcomic`、`img2pdf`。

3. （推荐）将站点 Cookie 写入插件目录下的 `cookies.txt`，一行即可：

```
your_cookie_string_here
```

> ⚠️ `cookies.txt` 已加入 `.gitignore`，不会也不应被提交到仓库，请注意保密。

## 使用方法

在 QQ 聊天中发送：

```
/JM 123456
```

其中 `123456` 为要下载的本子车号（Album ID）。

- 插件会先回复「⏳ 正在获取本子」，下载完成后发送 PDF 文件。
- 下载的文件保存在插件目录的 `downloads/` 下，不会自动删除。

## 配置

### option.yml（可选）

插件目录下的 `option.yml` 会作为 `jmcomic` 的配置加载，优先级高于默认配置。默认配置如下：

```yaml
download:
  image:
    suffix: .jpg
```

可以参照 `jmcomic` 的文档自行扩展 `dir_rule`、`client` 等配置项。下载目录会被强制覆盖为临时目录（用于生成 PDF），最终文件会复制到 `downloads/`。

## 目录结构

```
jmcomic_bot/
├── main.py           # 插件主代码
├── metadata.yaml     # 插件元信息
├── option.yml        # jmcomic 可选配置
├── requirements.txt  # 依赖列表
├── cookies.txt       # 站点凭证（不入库）
└── downloads/        # 下载的 PDF 文件（不入库）
```

## 免责声明

本项目仅供技术学习与个人使用，请遵守所在地区法律法规，尊重原作者版权。下载内容请勿传播。

## License

MIT
