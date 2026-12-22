AirLink 2.0：使用 GitHub Actions 自动编译 Windows EXE

本工程已加入 .github/workflows/build-windows.yml。

操作步骤：
1. 登录 https://github.com/ ，点击右上角 + -> New repository。
2. Repository name 填 AirLink，选择 Public 或 Private，然后 Create repository。
3. 在新仓库页面点 Add file -> Upload files。
4. 解压本 ZIP，把 AirLink2_开发工程 文件夹里面的所有内容（包括隐藏的 .github 文件夹）上传到仓库根目录；不要把外层 AirLink2_开发工程 文件夹再套一层。
5. 点 Commit changes。
6. 打开仓库上方 Actions 标签，进入 Build AirLink Windows EXE 工作流。
7. 如果没有自动开始，点 Run workflow -> Run workflow。
8. 等待工作流完成。成功后进入本次运行页面底部的 Artifacts，下载 AirLink-Windows-x64。
9. 解压下载的构建产物，得到 AirLink.exe。

说明：
- GitHub Actions 会在 Windows 云端运行 PyInstaller，并尝试启动 EXE 访问本机首页做冒烟测试。
- 只有工作流全部成功，才表示该次 Windows 构建和基础启动测试通过。
- GitHub Actions 构建产物默认保留 14 天，请及时下载。
- 第一次运行 AirLink.exe 时，Windows 防火墙可能询问网络访问权限；仅允许专用网络。
- 手机和电脑需要连接同一个 Wi-Fi。默认 PIN 为 246810。
