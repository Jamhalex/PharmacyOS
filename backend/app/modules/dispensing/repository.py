from app.core.exceptions import require
from app.modules.prescriptions.repository import current


def work(db, id):
    link = db.one(
        """select c.prescription_id from dispensings d join fill_cycles c on c.id=d.fill_cycle_id
       where d.id=:id""",
        id=id,
    )
    rx, cycle, left = current(db, link["prescription_id"])
    disp = db.get("dispensings", id, True)
    require(disp["fill_cycle_id"] == cycle["id"], "cycle_closed")
    return rx, cycle, left, disp
