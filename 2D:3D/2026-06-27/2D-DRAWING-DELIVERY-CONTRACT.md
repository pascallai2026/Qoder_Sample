# 2D 图纸交付条件（2D Drawing Delivery Contract）

> **适用范围**: 所有面向 **CAD Viewer DXF 扁平模式** 预览的 2D 平面图 / 展开图交付。
> **优先级**: 在面向 CAD Viewer 的 2D DXF 交付流程中，本文件作为强制交付前置条件，优先级高于默认 CAD skill 假设。
> **维护方**: 01-Pitcher / PM workflow
> **首版日期**: 2026-06-27
> **触发事件**: `square_faceplate.dxf` 两次预览失败（DIMENSION → TEXT 实体均被拒绝），最终采用纯几何方案通过。

---

## 1. 根因小结（Incident Summary）

### 1.1 事件时间线

| 阶段 | 产出 | Viewer 行为 | 根因 |
|---|---|---|---|
| V1 | `add_linear_dim()` 生成 `DIMENSION` 实体 | ❌ 报错 `Unsupported DXF entity DIMENSION` | CAD Viewer 扁平渲染器不支持 DIMENSION 复合实体 |
| V2 | 改用 `add_text()` + LINE 手绘标注 | ❌ 报错 `Unsupported DXF entity TEXT` | CAD Viewer 扁平渲染器同样不支持 TEXT 文本实体 |
| V3 | 仅保留 LINE / LWPOLYLINE / CIRCLE，尺寸信息以几何编码 | ✅ 正常渲染 | 仅基础几何实体被支持 |
| V4 | 孔位改用 `add_point()`（POINT 实体）表达"钻心点" | ❌ 报错 `Unsupported DXF entity POINT`；3D 预览也曾报 `DXF preview requires closed cut contours`（参考圆被误识别为切割轮廓） | POINT 不在白名单；参考圆须放入独立 REF 图层并移至 OUTLINE 外侧 |
| V5 | HOLES 层改用 LINE 十字标记（每孔 2 条短线），参考圆移至 REF 层 | ✅ 通过（待用户最终确认） | 仅使用 LINE / LWPOLYLINE / CIRCLE / ARC |

### 1.2 根因定位

CAD Viewer 的 **DXF 扁平模式渲染器**（flat-pattern renderer，用于展开图 / 平面图 2D 视图）基于有限实体白名单渲染，仅接受基础几何实体。**AutoCAD 复合实体、注释实体、填充实体均不在白名单内**。

### 1.3 影响范围

- 所有需要在 CAD Viewer 内直接预览的 `.dxf` 2D 平面图 / 展开图。
- 不影响 3D STEP / STL / 3MF / GLB 的主流程（这些走另一套渲染器）。
- 不影响离线交付（例如 ezdxf + matplotlib 导出的 PDF/SVG 图纸）。

---

## 2. 强制交付条件（Mandatory Delivery Conditions）

面向 CAD Viewer 的 2D DXF 文件必须满足以下全部条件，方可视为"预览就绪"：

### 2.1 实体白名单（Entity Whitelist）

DXF modelspace 中 **仅允许** 出现以下实体类型：

| 实体 | 用途 | 是否必须 |
|---|---|---|
| `LINE` | 直线段、尺寸线、延长线、箭头、引出线 | 可选 |
| `LWPOLYLINE` | 多段线、圆角轮廓、折弯线 | 可选 |
| `CIRCLE` | 圆孔、参考圆（编码数值） | 可选 |
| `ARC` | 圆弧段（独立于 LWPOLYLINE 时使用） | 可选 |
| `ELLIPSE` | 椭圆 / 椭圆弧（待验证，谨慎使用） | 可选 |

### 2.2 实体黑名单（Entity Blacklist）

以下实体 **严禁** 出现在面向 CAD Viewer 的 DXF 中：

| 实体 | 备注 |
|---|---|
| `DIMENSION` | 含线性、对齐、半径、直径、角度等所有 DIMENSION 子类 |
| `TEXT` | 单行文本 |
| `MTEXT` | 多行文本 |
| `POINT` | 钻心点 / 参考点（V4 确认拒绝）→ 用两条正交 LINE 组成"+" 十字替代 |
| `HATCH` | 填充 |
| `INSERT` / `BLOCK` | 块引用（即使内部只含白名单实体也需展开为几何） |
| `SPLINE` | 样条（待验证，建议用 LWPOLYLINE 拟合替代） |
| `LEADER` / `MULTILEADER` | 引线 |
| `TABLE` | 表格 |
| `IMAGE` / `WIPEOUT` | 图像 / 遮罩 |
| `SOLID` / `3DSOLID` / `REGION` | ACIS 实体 |
| `VIEWPORT` / `LAYOUT` 相关 | 布局实体 |

### 2.3 数值信息编码方案

当无法使用 TEXT 时，通过 **几何编码** 保留关键尺寸信息：

| 维度 | 几何编码方式 |
|---|---|
| 总长 / 总宽 | 尺寸线（LINE）实际跨度 = 标注数值，配延长线 + 箭头 |
| 圆角半径 R | 引出线末端放置 **参考圆**，半径 = 该 R 值 |
| 边距 / 间距 | 在特征附近放置 **参考圆**，半径 = 该距离值 |
| 孔径 | 直接用 CIRCLE（实际几何）表达，Viewer 可测直径 |
| 孔距 | 相邻孔圆心距 = 该间距值（等距布置由生成器保证） |

> 所有参考圆建议放在独立 `DIM` 或 `REF` 图层，便于下游按需开关 / 过滤。

### 2.4 单位与坐标系

- `$INSUNITS = 4`（毫米），`$MEASUREMENT = 1`（公制）。
- 原点位于零件几何中心（主对称面 / 主轮廓）。
- 主面在 XY 平面，正向朝上。

### 2.5 图层约定（Layer Convention）

| 图层 | 颜色 | 用途 |
|---|---|---|
| `OUTLINE` | 7（白） | 外轮廓、折弯线 |
| `HOLES` | 1（红） | 安装孔、开孔 |
| `DIM` | 3（绿） | 尺寸几何（尺寸线、延长线、参考圆、箭头、引出线） |
| `REF` | 5（蓝） | 辅助参考几何（可选） |

---

## 3. 交付前验证清单（Pre-Delivery Checklist）

每次生成面向 CAD Viewer 的 DXF 后，必须执行：

```bash
# 1. 实体类型白名单校验
python3 - <<'PY'
import ezdxf
from collections import Counter
doc = ezdxf.readfile("<output>.dxf")
allowed = {"LINE", "LWPOLYLINE", "CIRCLE", "ARC", "ELLIPSE"}
counts = Counter(e.dxftype() for e in doc.modelspace())
offending = {k: v for k, v in counts.items() if k not in allowed}
print("entities:", dict(counts))
assert not offending, f"BLACKLISTED entities: {offending}"
print("OK: all entities in whitelist")
PY

# 2. 刷新 CAD Viewer 输出目录
cp <output>.dxf <session-output-dir>/<output>.dxf
```

- [ ] 实体类型校验通过（无黑名单实体）。
- [ ] 关键尺寸可通过 Viewer 测量还原（尺寸线跨度 = 设计值）。
- [ ] 参考圆已生成且半径正确（R 圆角、边距）。
- [ ] `_output` 目录已同步最新 DXF。
- [ ] Viewer URL 已强刷（Cmd/Ctrl+Shift+R）且无报错卡片。

---

## 4. 备选交付路径（Fallback Delivery Paths）

当用户 **明确要求可读文本标注**（例如对外交付图纸、客户评审、归档）时，不要强行塞进 CAD Viewer 扁平模式，改用以下任一路径：

| 路径 | 工具 | 适用场景 |
|---|---|---|
| **PDF 图纸** | `ezdxf` + `matplotlib` backend (`odafc.addon.odafc` 或 `ezdxf.addons.drawing`) | 对外交付、客户评审、归档 |
| **SVG 图纸** | `ezdxf` + `drawing` addon | Web 嵌入、二次编辑 |
| **PNG 快照** | `ezdxf` + `matplotlib` | 快速预览、IM 分享 |
| **STEP 3D 平板** | `build123d` extrude → `scripts/step` → CAD Viewer 3D 模式 | 需要 3D 视图而非平面图 |

> 当走 PDF/SVG/PNG 路径时，可自由使用 DIMENSION / TEXT / MTEXT 实体，因不再受 CAD Viewer 扁平渲染器限制。

---

## 5. 工作流集成（Workflow Integration）

在 01-Pitcher 的 BIBLE 与 CAD skill 触发流程中：

1. **需求接收阶段**: 当用户请求"2D 平面图 / 展开图 / 面板图 / DXF"时，主动确认目标预览通道：
   - (a) CAD Viewer 内预览 → 走本文件白名单路径。
   - (b) 对外交付 PDF/SVG → 走备选路径，可使用完整 DXF 实体。
   - (c) 两者都要 → 同时生成两个版本（`<name>.dxf` 几何版 + `<name>_draw.pdf` 含文本标注版）。

2. **生成阶段**: 生成器源码中将"面向 CAD Viewer"作为默认目标，并在 docstring 头部列出本文件路径。

3. **验证阶段**: 交付前必跑 §3 的白名单校验脚本；校验不通过视为 **交付缺陷**，不得发布 Viewer URL。

4. **记忆沉淀**: 后续新发现的兼容性问题（如 `ARC` / `ELLIPSE` 实际行为、新 Viewer 版本支持情况）应追加到本文件 §1 或 §2 并更新首版日期。

---

## 6. 已知限制与待验证项（Open Questions）

| 项 | 状态 | 下一步 |
|---|---|---|
| `ARC` 独立实体（非 LWPOLYLINE bulge）| 待验证 | 下次遇到时实测 |
| `ELLIPSE` 实体 | 待验证 | 避免在关键交付中使用，优先用 CIRCLE + 缩放变换 |
| `SPLINE` 实体 | 待验证，预期不支持 | 用 LWPOLYLINE 多段拟合替代 |
| Viewer 后续版本是否开放 TEXT 支持 | 未知 | 关注 CAD Viewer Release Notes |
| 参考圆半径过小 / 过大时的可视化问题 | 观察中 | 根据实际零件尺寸调整 `ref_radius_scale` 参数 |

---

## 7. 变更记录（Changelog）

| 日期 | 版本 | 变更 | 触发 |
|---|---|---|---|
| 2026-06-27 | v1.0 | 首版发布；沉淀 DIMENSION + TEXT 根因 | `square_faceplate.dxf` 两次预览失败 |
| 2026-06-27 | v1.1 | 追加 POINT 黑名单；新增 LINE 十字钻心替代方案；明确"唯一闭合轮廓"规则；增加 REF 图层分工 | V4 POINT 报错 + 3D 预览 `closed cut contours` 警告 |

---

**签署**: 01-Pitcher（PM workflow）
**下次评审**: 当发现新实体兼容性问题，或 CAD Viewer 升级 DXF 渲染能力时触发评审。
