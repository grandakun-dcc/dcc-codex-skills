---
name: marmoset-quick-bake
description: Bake fresh FBX geometry through Marmoset MCP with clean materials. Use for 八猴快速烘焙, 重烘焙, 法线, AO or 透贴. Verify source versions and outputs. Do not use for presentation rendering.
---

# 八猴快速烘焙

## 交付约定

- 优先完成用户指定的 FBX 烘焙。用户已授权重烤时继续执行，不重复询问参数。
- 默认输出到桌面，命名为原 FBX 文件名加后缀，如 `2_normal.tga`、`2_ao.tga`、`2_alpha.tga`。不要使用快照文件名作为交付名。
- 用户明确给出的参数、目录、格式和命名优先。修改 Padding 时只修改对应设置。
- 不修改原 FBX、美术源贴图、P4 或 Unity 资源。只在烘焙场景中隔离材质。
- 临时快照、脚本、检查图和日志放到工程外的独立临时目录。默认只交付三张贴图。

## 默认参数

| 设置 | 默认值 |
|---|---|
| 贴图 | Tangent Normals、Ambient Occlusion、Alpha Mask |
| 分辨率 | 2048 × 2048 |
| 格式、位深 | TGA、8 bit/channel |
| Output Samples | 16 |
| Padding | **Custom** |
| Padding Size | **4.0** |
| Output Soften | 0 |
| Tangent Space | Mikk，法线 X/Y/Z 均不翻转 |
| Cage | Smooth Cage，先估算，不盲设巨大偏移 |
| Geometry | 高模投射到低模，Use Hidden Meshes=true，Ignore Transforms=false |
| Ignore Back Faces | true，出现漏投射再结合几何检查 |
| AO | 256 rays，Search Distance=0，Two Sided=true，Floor Occlusion=false |
| Tile Mode | 0，Single Texture Set；多材质或 UDIM 另按用户要求处理 |

`edgePaddingSize=4.0` 必须与 `edgePadding="Custom"` 一起设置并读回。使用 Moderate 时不能声称已启用指定的自定义宽度。

## 1. 确认 MCP 与场景归属

1. 发现当前工具，确认存在 `baker_create`、`baker_set_settings`、`baker_set_maps`、`baker_bake` 等烘焙接口。不要仅以“插件文件存在”判断接通。
2. 本机已验证的项目是 **LandgrafRalle/toolbag-mcp 0.1.0**，适用于本机 Toolbag **5.0.0.7**。`dcc-mcp-marmoset 0.1.3` 没有专用烘焙接口，不要混淆。
3. 本机 CLI 为 `%USERPROFILE%\.toolbag-mcp\venv\Scripts\toolbag-mcp.exe`；可先运行 `doctor`，再做一次实际 MCP 场景读取。
4. 常规烘焙使用专用 MCP 工具或 MCP stdio 客户端。不得把原生 Python 烘焙冒充 MCP 烘焙，也不要为此开启 Allow Python execution。
5. Toolbag 未运行时，确认安装位置后用 `subprocess.Popen` 启动插件入口，使用正确的 Toolbag 工作目录。只把启动脚本用于启动插件。捕获等待超时；进程仍在运行不是启动失败。
6. 保持 Toolbag MCP 小窗口开启。5007 使用 `onPeriodicUpdate`，没有 `onFrameUpdate`；不要依赖后者。
7. 不销毁用户现有未保存场景。只修改已确认属于本任务的 Baker；现有窗口忙碌、弹窗阻塞或持续超时时，停止重发相同请求。
8. 必要时用独立 Toolbag 实例和空闲 loopback 端口完成任务。MCP 客户端使用 `TOOLBAG_MCP_NO_FOCUS=1`，避免多实例时误激活另一个窗口。明确告知用户使用独立实例。
9. 独立插件会改写 `%USERPROFILE%\.toolbag-mcp\plugin.json`、`job.json`。事前保存，结束后仅在状态仍属于本任务或已被本任务删除时恢复；不得覆盖第三方新会话，不输出令牌。

## 2. 锁定本次源文件，阻止旧版本烘焙

**每次重烤都重新读取磁盘 FBX，不能复用上轮内存网格。**

1. 确认输入绝对路径，记录修改时间、字节数、完整 SHA-256。文件同名、同面数都不能证明版本一致。
2. 创建本任务独占、位于工程外的工作目录。运行：

   ```powershell
   python "<本技能目录>\scripts\source_snapshot.py" prepare --source "<FBX绝对路径>" --work-dir "<已创建的独占临时目录>"
   ```

3. 脚本生成带内容哈希的 FBX 快照和 `source.json`，验证快照字节与原文件一致。**MCP 实际导入返回的 `snapshot` 路径**，避免同名路径缓存。
4. 导入前、正式烘焙前、烘焙后及交付前分别运行：

   ```powershell
   python "<本技能目录>\scripts\source_snapshot.py" verify --manifest "<临时目录>\source.json"
   ```

5. 原文件或快照哈希变化时，废弃本轮输出，重新准备快照并导入。不得继续沿用旧模型。
6. 记录实际导入的对象 UID、层级、高低模面数和世界包围盒。对象必须来自本次导入回包。
7. 检查低模 UV 图层、有效面积和范围；工具不暴露 UV 时，用独立 FBX 解析或 Blender 空场景读取本次快照。不要误计 Blender 默认立方体，不要以相同面数代替网格或 UV 核验。不能确认有效 UV 时，先补齐证据再正式烤图。
8. 不用 skew 预览来代替 UV 检查，它会改材质或蒙版。该版本 `baker.low_mesh_data` 读取还会标记 Cage 待重算，不要把它当作无副作用的普通读取。

## 3. 正确建立高低模组

1. 网格有配对的 `_high` / `_low` 后缀时使用 `baker_quick_load`，检查返回组均包含有效 High 和 Low。
2. 无后缀时用 `scene_import_model` 导入快照，检查所有网格。创建 Bake Group，再将正确对象放入 High / Low。
3. 已验证的无后缀例子是 `Pal008_FireA02_HD1`（664 三角面）为低模、`HD2`（24,608 三角面）为高模。这些面数是历史例子，**不是将来选模的固定条件**。
4. 面数仅为辅助证据，结合命名、包围盒、位置和几何判断。不能把两个不相关模型按面数强配；多对象有歧义时先确认配对。
5. 移动层级时保留父级变换，读回移动前后世界包围盒。不要只移动带非零父变换的 Mesh 而丢失父级变换。
6. 删除 FBX 引用节点会断开原引用关系。临时场景可在确认网格已经正确移出后删除空节点；用户继续使用的场景不能因此声称“会自动跟随原 FBX 更新”。
7. 烘焙组显示使用 `baker_set_visible` / `baker_isolate`。不要随意改 Mesh/SubMesh 的隐藏状态；High 被组隐藏不等于不能参与烘焙。

## 4. 隔离原材质，执行纯几何烘焙

1. FBX 可带颜色、法线、位移或透明贴图路径；导入后出现贴图不等于 MCP 在烘焙后主动挂图。
2. 对普通法线/AO/透贴几何烘焙，分别创建干净 High、Low 材质，用 `material_assign` 指定到对象及其子网格。
3. 用 `material_get(fields=true)` 核验 **两个材质的非空贴图引用均为零**，位移与透明着色通道未启用，再用 `object_get` 确认实际 SubMesh 指向干净材质。
4. 不只清空 Albedo。高模的旧 Normal Map 可能参与新烘焙；原法线、位移和透明引用都要核验。
5. 若用户明确要求转移材质或贴图细节，按指定通道保留；不得套用纯几何清空规则。
6. 不调用 `applyPreviewMaterial`，也不把烘焙输出挂回高模。需要预览时仅给低模使用单独预览材质，并明确说明。
7. 不为快速烘焙持久改变全局导入偏好。若临时改变了偏好，结束时恢复。

## 5. 配置、读回、烘焙

1. 用 `baker_set_settings` 设置输出到临时目录中的 `<原文件名>.tga`，其余字段按默认表或用户参数填写。5007 没有 `geometryMode`、`interactive` 等公开字段，先查能力，不盲设。
2. 用 `baker_get` 读取所有 maps，先禁用不需要的图，再用 `baker_set_maps` 启用 Normals、Ambient Occlusion、Alpha Mask，suffix 分别为 `normal`、`ao`、`alpha`。
3. 设置法线翻转及 AO 参数；执行 `baker_set_cage(estimate=true)`。Cage 返回 null 可能是自动估算哨兵值，不要立即当作失败，也不能当作投射成功证据。
4. 再读回高低模组、材质引用、分辨率、Custom Padding、宽度和启用的 maps；再次核验源快照。
5. **实际调用 MCP `baker_bake`**，检查返回文件路径和成功状态。超时后先核对作业及输出是否已经完成，不盲目重复烤图。
6. 不宣称 Python 触发的 bake 是交互烘焙。界面上的 Interactive 模式和 Auto-Reload 另作检查，避免它们随后改写交付文件。

## 6. 检查并交付

1. 解码三张图，确认格式、位深、尺寸及有效像素，不能只检查文件存在或大小。
2. Alpha Mask 是黑白遮罩；只有黑、白两种像素也合法。TGA 的 A 通道全为 255 不代表 RGB 遮罩无效。检查 RGB 黑白范围、边缘和投射轮廓。
3. 用 Alpha 的有效区域统计法线/AO变化，检查细节和遮蔽。低 UV 占用率可能正常，不能只按整图平均值判断空图。
4. 生成临时预览并目视检查漏投射、穿透、错配、UV变形和背景；有问题时先查配对、位置、Cage 和背面，再调整射线。
5. 检查通过且源哈希未变后，再将三张图复制到用户指定目录，核验落盘哈希。重烤覆盖已有目标是本次请求的授权，不覆盖无关文件。
6. 关闭本任务独立实例、恢复 MCP 状态、清理本任务临时文件，保留用户原窗口。用户要求保存场景时保留必要依赖或打包，不删除场景仍引用的快照。
7. 交付文字包含源文件版本（时间、字节数或短哈希）、关键参数和文件链接。若原窗口没有更新，明确区分“本次烘焙场景”和“用户原窗口”；不要把旧窗口展示成新结果。
8. 最终用 `computer://` 链接输出贴图。原 FBX 在本次任务外被替换后的版本不能归因给本次烘焙；明确记录导入的是哪一版。
