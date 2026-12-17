TOTALS = """select i.id,i.dispensing_id,i.gross_amount,i.approved_amount,i.billing_path,i.created_at,
 coalesce((select sum(p.amount) from payments p where p.invoice_id=i.id),0) received,
 coalesce((select sum(a.amount) from payment_adjustments a join payments p on p.id=a.payment_id
    where p.invoice_id=i.id),0) adjusted from invoices i"""
