# 发布前检查

仅将本仓库上传到 GitHub。运行产生的工程副本、配置和回执可能包含项目标识、路径及第三方器件信息，请留在本地。仓库中的 `.agents` 和 `.github` 是必要目录，上传时须保留。

## 本地检查

在解压后的仓库根目录执行。初始化命令仅用于尚未建立 Git 仓库的目录。

```powershell
git init -b main
git add --all
python -B -m unittest discover -s tests -v
git status --short
git diff --cached --check
git diff --cached --stat
```

检查暂存文件和 [LICENSE](../LICENSE) 中的版权署名。首次提交前，请在本仓库设置适合公开的 Git 身份。GitHub 的私密邮箱可在账号设置中查询。

```powershell
git config --local user.name '你的公开显示名'
git config --local user.email '你的 GitHub noreply 邮箱'
git commit -m 'Initial public release'
```

在 GitHub 创建空仓库后，替换下面的地址并执行。

```powershell
git remote add origin https://github.com/你的账号/你的仓库.git
git push -u origin main
```

公开前检查 GitHub 页面中的 README、Skill 目录和 Actions 结果。若比赛要求展示过程，请保留真实的后续提交记录与授权演示材料。
