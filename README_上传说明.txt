AirLink 3.0 Windows 桌面客户端更新包

此包采用新增目录和新增 workflow 的方式，不覆盖你仓库中原有的 AirLink 2.0 文件。

需要上传到 GitHub 仓库根目录的内容：
- desktop_client 文件夹
- .github/workflows/build-windows-desktop.yml（隐藏目录 .github 也要上传）

上传方法：
1. 解压本 ZIP。
2. 在 GitHub 仓库 Code 页面点击 Add file -> Upload files。
3. 将解压目录中的 desktop_client 文件夹和 .github 文件夹拖到上传区域。
4. Commit changes。
5. 打开 Actions，选择左侧 Build AirLink Windows Desktop EXE。
6. 等待运行结束。成功后下载 Artifact：AirLink-Windows-x64-Desktop。

注意：不要删除旧的 AirLink 2.0 文件。新版独立桌面程序源代码放在 desktop_client 子目录，iPhone 网页页面仍由它提供。默认 PIN 246810，端口 8765。
