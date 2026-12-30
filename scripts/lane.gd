class_name Lane
extends RefCounted
## Oil pattern on a 39 board x 60 ft grid. Board 1 is the right edge. d = metres past the foul line.
const FT := 0.3048
const IN := 0.0254
const WIDTH := 41.5 * IN
const BOARD := WIDTH / 39.0
const LENGTH := 60.0 * FT
const PATTERNS := {
	"house": {"name": "House shot", "len": 40, "vol": 30.0, "side": 0.10, "flat": 9.0},
	"short": {"name": "Short 34", "len": 34, "vol": 26.0, "side": 0.40, "flat": 7.0},
	"medium": {"name": "Sport 41", "len": 41, "vol": 28.0, "side": 0.42, "flat": 8.0},
	"long": {"name": "Long 46", "len": 46, "vol": 30.0, "side": 0.50, "flat": 10.0},
}
var key: String
var oil := PackedFloat32Array()

func _init(k := "house") -> void:
	key = k
	var p: Dictionary = PATTERNS[k]
	oil.resize(39 * 60)
	for f in 60:
		for b in 39:
			if f >= p.len:
				continue
			var across: float = p.side + (1.0 - p.side) * (1.0 - smoothstep(0.0, 1.0, (absf(b - 19) - p.flat) / 7.0))
			oil[f * 39 + b] = p.vol * across * (1.0 - 0.55 * f / p.len) * smoothstep(0.0, 1.0, (p.len - f) / 5.0)

static func board_to_x(b: float) -> float: return (20.0 - b) * BOARD
static func x_to_board(x: float) -> float: return 20.0 - x / BOARD

func at(x: float, d: float) -> float:
	var b := clampf(x_to_board(x) - 1.0, 0.0, 38.0)
	var f := clampf(d / FT - 0.5, 0.0, 59.0)
	var b0 := mini(37, int(b))
	var f0 := mini(58, int(f))
	var i := f0 * 39 + b0
	return lerpf(lerpf(oil[i], oil[i + 1], b - b0), lerpf(oil[i + 39], oil[i + 40], b - b0), f - f0)

## A rolling ball strips oil from its track. Call once per foot travelled.
func wear(x: float, d: float, take := 0.05) -> void:
	var f := int(d / FT)
	var c := roundi(x_to_board(x)) - 1
	if f < 0 or f > 59: return
	for b in range(maxi(0, c - 2), mini(38, c + 2) + 1):
		oil[f * 39 + b] *= 1.0 - take * (1.0 - absf(b - c) / 3.0)
