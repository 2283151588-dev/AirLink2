AirLink 2.0 开发工程

当前功能：
- iPhone Safari 扫码访问 Windows
- PIN 密码登录
- iPhone/电脑上传到 Windows 接收文件夹
- Windows 共享文件夹中的文件可在 iPhone 下载
- 上传进度条
- 单文件打包为 Windows x64 EXE 的构建脚本

如何生成 EXE（必须在 Windows 电脑执行）：
1. 安装 Python 3.10 或更新版本：https://www.python.org/downloads/
   安装时勾选 Add Python to PATH。
2. 解压本工程文件夹。
3. 双击 build_windows.bat，等待编译。
4. 生成 dist\AirLink.exe。
5. 将 AirLink.exe 复制到一个独立文件夹并运行。
6. 首次运行防火墙弹窗选择允许“专用网络”。
7. 手机与电脑连接同一个 Wi-Fi，打开电脑自动弹出的浏览器页面，扫码并输入默认密码 246810。

双向传输说明：
- 手机传电脑：网页中选择文件上传，保存到 AirLink_接收文件。
- 电脑传手机：把文件复制到 AirLink_共享文件，手机页面刷新后点“下载到手机”。

当前限制：
- 当前构建工程尚未在 Windows 实机编译验证，因此这里没有伪称已交付可运行 EXE。
- 断点续传、设备自动发现、TLS 加密、用户自定义密码界面尚未实现。
- 目前为同一局域网网页直连，不支持蜂窝网络跨网传输。
- 默认 PIN 246810 仅适合可信局域网测试；不要将服务暴露到公网。
