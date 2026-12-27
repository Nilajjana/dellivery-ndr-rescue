# app/queries.py
from sqlalchemy import text

INSERT_CONVERSATION = text("""
    INSERT INTO conversations (id, ndr_id, status, language, created_at)
    VALUES (:id, :ndr_id, 'open', :language, now())
    RETURNING id, ndr_id, status, language;
""")

SELECT_CONVERSATION_BY_ID = text("""
    SELECT id, ndr_id, status, language
    FROM conversations
    WHERE id = :cid;
""")

SELECT_CONVERSATION_BY_AWB = text("""
    SELECT c.id, c.ndr_id, c.status, c.language
    FROM conversations c
    JOIN ndr_events n ON c.ndr_id = n.ndr_id
    WHERE n.awb = :awb;
""")

UPDATE_CONVERSATION = text("""
    UPDATE conversations
    SET status = :status, language = :language, last_customer_msg_at = now()
    WHERE id = :cid;
""")

INSERT_MESSAGE = text("""
    INSERT INTO messages (conversation_id, sender, body)
    VALUES (:cid, :sender, :body)
    RETURNING id, sender, body, created_at;
""")

INSERT_PENDING_OUTCOME = text("""
    INSERT INTO outcomes (conversation_id, action, slot_date, slot, confirmed_at)
    VALUES (:cid, 'reattempt', :slot_date, :slot, NULL)
    RETURNING id;
""")

SELECT_PENDING_OUTCOME = text("""
    SELECT id, slot_date, slot
    FROM outcomes
    WHERE conversation_id = :cid AND confirmed_at IS NULL
    ORDER BY id DESC LIMIT 1;
""")

CONFIRM_OUTCOME = text("""
    UPDATE outcomes
    SET confirmed_at = now()
    WHERE conversation_id = :cid AND confirmed_at IS NULL;
""")

INSERT_TMS_WRITEBACK = text("""
    INSERT INTO tms_writebacks (outcome_id, idempotency_key, payload, status, tries)
    VALUES (:outcome_id, :idem_key, CAST(:payload AS jsonb), 'pending', 0)
    RETURNING id;
""")

SELECT_AWB_BY_CONVERSATION = text("""
    SELECT n.awb
    FROM conversations c
    JOIN ndr_events n ON c.ndr_id = n.ndr_id
    WHERE c.id = :cid;
""")

INSERT_TIMELINE_EVENT = text("""
    INSERT INTO timeline_events (awb, event_type, actor, detail)
    VALUES (:awb, :event_type, :actor, CAST(:details AS jsonb));
""")

# customers
INSERT_CUSTOMER = text("""
    INSERT INTO customers (name, phone, phone_hash, preferred_language)
    VALUES (:name, :phone, :phone_hash, :preferred_language)
    ON CONFLICT (phone_hash) DO NOTHING
    RETURNING id;
""")

SELECT_CUSTOMER_BY_PHONE_HASH = text("""
    SELECT id FROM customers WHERE phone_hash = :phone_hash;
""")

# brands (shipments.brand_id is NOT NULL, so we need the brand row)
INSERT_BRAND = text("""
    INSERT INTO brands (name, tone, allowed_actions, languages)
    VALUES (:name, :tone, :allowed_actions, :languages)
    ON CONFLICT (name) DO NOTHING
    RETURNING id;
""")

SELECT_BRAND_BY_NAME = text("""
    SELECT id FROM brands WHERE name = :name;
""")

# shipments
INSERT_SHIPMENT = text("""
    INSERT INTO shipments (awb, brand_id, customer_id, payment_mode, cod_amount,
                           address_line1, city, pincode, landmark, items)
    VALUES (:awb, :brand_id, :customer_id, :payment_mode, :cod_amount,
            :address_line1, :city, :pincode, :landmark, CAST(:items AS jsonb))
    ON CONFLICT (awb) DO NOTHING;
""")

# ndr_events
INSERT_NDR_EVENT = text("""
    INSERT INTO ndr_events (ndr_id, awb, reason_code, courier_remark,
                            attempt_no, attempted_at)
    VALUES (:ndr_id, :awb, :reason_code, :courier_remark,
            :attempt_no, :attempted_at)
    ON CONFLICT (ndr_id) DO UPDATE SET
        reason_code = EXCLUDED.reason_code,
        courier_remark = EXCLUDED.courier_remark,
        attempt_no = EXCLUDED.attempt_no,
        attempted_at = EXCLUDED.attempted_at
    RETURNING ndr_id;
""")

# conversations (existing checks + insert)
SELECT_CONVERSATION_BY_NDR_ID = text("""
    SELECT id FROM conversations WHERE ndr_id = :ndr_id;
""")

INSERT_CONVERSATION = text("""
    INSERT INTO conversations (id, ndr_id, status, language, created_at)
    VALUES (:id, :ndr_id, 'open', :language, now())
    RETURNING id, ndr_id, status, language;
""")

INSERT_MESSAGE = text("""
    INSERT INTO messages (conversation_id, sender, body)
    VALUES (:cid, :sender, :body)
    RETURNING id, sender, body, created_at;
""")