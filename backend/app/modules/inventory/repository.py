def candidates(db, id, lock):
    if lock:
        db.rows(
            "select id from medication_products where medication_id=:id order by id for update",
            id=id,
        )
        db.rows(
            """select p.id from medication_packages p join medication_products r on p.product_id=r.id
          where r.medication_id=:id order by p.id for update of p""",
            id=id,
        )
    return db.rows(
        """select l.* from inventory_lots l join medication_packages p on p.id=l.package_id
        join medication_products r on r.id=p.product_id join medications m on m.id=r.medication_id
        where m.id=:id and m.is_active and r.is_active and p.is_active
        and l.units_per_package_snapshot=p.dispensing_units_per_package order by l.id"""
        + (" for update of l" if lock else ""),
        id=id,
    )
