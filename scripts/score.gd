class_name Score
extends RefCounted
## Ten-pin scoring over a flat list of pin counts.
static func frames(r: Array) -> Array:
	var out := []
	var i := 0
	var total = 0
	for f in 10:
		var fr := {"rolls": [], "score": null, "done": false, "total": null}
		var n := r.size() - i
		if f == 9:
			fr.rolls = r.slice(i, i + 3)
			fr.done = fr.rolls.size() == 3 or (fr.rolls.size() == 2 and r[i] + r[i + 1] < 10)
			if fr.done: fr.score = fr.rolls.reduce(func(a, b): return a + b, 0)
		elif n > 0:
			if r[i] == 10:
				fr.rolls = [10]; fr.done = true
				if n > 2: fr.score = 10 + r[i + 1] + r[i + 2]
				i += 1
			else:
				fr.rolls = r.slice(i, i + 2); fr.done = n > 1
				if n > 1 and r[i] + r[i + 1] < 10: fr.score = r[i] + r[i + 1]
				elif n > 2: fr.score = 10 + r[i + 2]
				i += 2
		if total != null and fr.score != null: total += fr.score
		else: total = null
		fr.total = total
		out.append(fr)
	return out

static func total(r: Array) -> int:
	var t := 0
	for f in frames(r):
		if f.total != null: t = f.total
	return t

static func over(r: Array) -> bool: return frames(r)[9].done

## True when the next ball needs all ten pins standing.
static func fresh_rack(r: Array) -> bool:
	var fs := frames(r)
	for f in 10:
		if fs[f].done: continue
		var a: Array = fs[f].rolls
		if a.is_empty(): return true
		if f < 9: return false
		return (a.size() == 1 and a[0] == 10) or (a.size() == 2 and ((a[0] == 10 and a[1] == 10) or (a[0] != 10 and a[0] + a[1] == 10)))
	return true

static func marks(f: Dictionary, last: bool) -> Array:
	var a: Array = f.rolls
	var n := func(v): return "-" if v == 0 else str(v)
	if not last:
		if a.size() == 1 and a[0] == 10: return ["", "X"]
		if a.size() == 2 and a[0] + a[1] == 10: return [n.call(a[0]), "/"]
		return a.map(n)
	var out := []
	for i in a.size():
		var fresh: bool = i == 0 or (i == 1 and a[0] == 10) or (i == 2 and ((a[0] == 10 and a[1] == 10) or (a[0] != 10 and a[0] + a[1] == 10)))
		out.append(("X" if a[i] == 10 else n.call(a[i])) if fresh else ("/" if a[i - 1] + a[i] == 10 else n.call(a[i])))
	return out
