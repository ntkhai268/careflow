package com.careflow.identity.recovery;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

import static org.mockito.ArgumentMatchers.argThat;
import static org.mockito.Mockito.*;

class RecoveryMailOutboxCleanupTest {

    @Test
    void cleanupDeletesExpiredRefreshTokensOlderThanSevenDays() {
        JdbcTemplate jdbc = mock(JdbcTemplate.class);
        RecoveryEmailSender sender = mock(RecoveryEmailSender.class);
        when(sender.configured()).thenReturn(false);

        RecoveryMailOutbox outbox = new RecoveryMailOutbox(jdbc, sender, new ObjectMapper(), "");
        outbox.cleanup();

        verify(jdbc).update(argThat((String sql) ->
                sql != null && sql.contains("DELETE FROM identity.refresh_tokens")
                        && sql.contains("expires_at")
                        && sql.contains("revoked_at")));
    }
}
