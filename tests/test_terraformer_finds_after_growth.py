"""Карта выросла влево и вверх — после перезапуска находки на тех же местах."""
from stamina.terraformer_trainer import TrainerModel


def test_finds_survive_growth_and_reload() -> None:
    m = TrainerModel(64, 40, seed=20261223)
    cell = next(c for c in sorted(m.finds) if c[0] > 10 and c[1] > 10)
    kind = m.finds[cell]
    m.revealed.add(cell)
    m.units[0].x, m.units[0].y = 1, 1
    assert m.expand_around(1, 1)
    moved = (cell[0] - m._elev_shift[0], cell[1] - m._elev_shift[1])
    assert moved != cell and m.finds[moved] == kind

    back = TrainerModel.from_blueprint(m.to_blueprint())
    assert moved in back.revealed
    assert {c: f for c, f in back.finds.items() if not m.on_site(*c)} == {
        c: f for c, f in m.finds.items() if not m.on_site(*c)}
