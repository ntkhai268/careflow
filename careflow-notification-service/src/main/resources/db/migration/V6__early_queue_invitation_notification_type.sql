ALTER TABLE notification.notifications
    DROP CONSTRAINT IF EXISTS ck_notification_type;

ALTER TABLE notification.notifications
    ADD CONSTRAINT ck_notification_type
        CHECK (notification_type IN (
            'APPOINTMENT_CONFIRMED', 'VISIT_TICKET_ISSUED', 'CHECK_IN_SUCCESS',
            'QUEUE_NEAR_TURN', 'QUEUE_CALLED', 'QUEUE_MISSED', 'QUEUE_NO_SHOW',
            'QUEUE_EARLY_INVITATION', 'LAB_ORDER_CREATED', 'LAB_READY', 'LAB_RESULT_AVAILABLE',
            'RETURN_FOR_REVIEW', 'PRESCRIPTION_AVAILABLE', 'FOLLOW_UP_SCHEDULED'
        ));
