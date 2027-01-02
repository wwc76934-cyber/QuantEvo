"""P05-J: autonomous draft review before immutable submission."""
from quantevo.p05i import LAB as ILAB, OUT as IOUT, read, save, fingerprint, digest

LAB=ILAB.parent/'p05j'
OUT=IOUT.parent/'p05j'
RUNS=LAB/'runs'
CAP=6_120_000
TASKS={
    'downside':'在动态中证500中，研究下行波动占总体波动的比例是否具有截面预测、增量、稳健与交易价值。自主提出可证伪的经济方向，选择公式和窗口。',
    'jump':'在动态中证500中，研究近期最大单日绝对收益在历史路径中所占比重能否形成满足预测、增量、稳健和交易条件的截面因子。自主定义窗口、公式和经济方向。',
    'drawdown':'在动态中证500中，研究当前复权收盘价相对近期自身历史最高收盘价的回撤能否形成兼具预测、增量、稳健和交易价值的截面指标。自主选择经济解释、方向、窗口和实现。'
}
