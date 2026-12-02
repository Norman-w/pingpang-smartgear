# v10 浇注模具辅助工具

两件独立的 PETG 工具：

- `handle_wrench`：单把手、闭口环形套把。把手轴向套入 X/Y/Z 紧固杆把手；把手最大包络约 Ø40 mm，内腔直径 41.2 mm，套入深度 13 mm。环圈到把手采用宽大的圆弧渐变承力连接。
- `pu_mixer`：电钻夹持式 PU AB 胶搅拌棒。电钻端是实心 Ø10 mm、长 40 mm 的夹持段，下方为 Ø6.5 mm 杆，中间用 7 mm 长、约 27° 的锥形渐变连接；底部为三叶 28° 螺距轴流桨，最大包络约 Ø35 mm，距杯底约 1.5–2 mm，适合约 Ø45 mm 内径的杯子。

单位为 mm。搅拌棒用于低速搅拌，不能当高速金属搅拌器使用；首次使用先低速确认偏心和夹持可靠性。

## 导出

```sh
openscad -D 'FEATURE="handle_wrench"' -o handle_wrench.stl tools.scad
openscad -D 'FEATURE="pu_mixer"' -o pu_mixer.stl tools.scad
```

这两个工具不属于模具本体，也不改变现有 A–G 模具和 X/Y/Z/J 螺杆。
