TOTALS = """select i.*,
 coalesce((select sum(p.amount) from payments p where p.invoice_id=i.id),0) received,
 coalesce((select sum(a.amount) from payment_adjustments a join payments p on p.id=a.payment_id
    where p.invoice_id=i.id),0) adjusted from invoices i"""
