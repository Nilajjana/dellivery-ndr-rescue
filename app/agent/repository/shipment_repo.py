"""Shipment data access."""
from app.queriesall import queries as q


def create_shipment(db, awb, brand_id, customer_id, payment_mode, cod_amount,
                    address_line1, city, pincode, landmark, items):
    db.execute(q.INSERT_SHIPMENT, {
        "awb": awb,
        "brand_id": brand_id,
        "customer_id": customer_id,
        "payment_mode": payment_mode,
        "cod_amount": cod_amount,
        "address_line1": address_line1,
        "city": city,
        "pincode": pincode,
        "landmark": landmark,
        "items": items,
    })
