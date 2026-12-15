package com.careflow.identity.security;

import com.careflow.identity.domain.*;
import com.careflow.identity.repository.RefreshTokenRepository;
import io.jsonwebtoken.JwtException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class JwtRotatedSessionContinuityTest {
    private RefreshTokenRepository sessions;
    private JwtService jwt;
    private User user;
    private RefreshToken initial;
    private RefreshToken successor;
    private String token;

    @BeforeEach void setup() {
        sessions=mock(RefreshTokenRepository.class);
        jwt=new JwtService(SigningTestKeys.keys(), 60000, "issuer", "aud", sessions);
        user=new User(); user.setId(UUID.randomUUID()); user.setRole(UserRole.DOCTOR); user.setStatus(UserStatus.ACTIVE);
        initial=session(user,"binding"); successor=session(user,"binding");
        when(sessions.findById(initial.getId())).thenReturn(Optional.of(initial));
        token=jwt.issue(user,initial.getId());
        initial.revoke(Instant.now(),"successor-hash");
        when(sessions.findForPushByTokenHash("successor-hash")).thenReturn(Optional.of(successor));
    }
    private RefreshToken session(User owner,String binding) {
        var value=new RefreshToken(); value.setId(UUID.randomUUID());value.setUser(owner);value.setDpopJkt(binding);
        value.setExpiresAt(Instant.now().plusSeconds(3600)); return value;
    }
    @Test void rotationKeepsExistingAccessTokenBoundToActiveSuccessor() {
        assertThat(jwt.parse(token).sessionId()).isEqualTo(successor.getId());
    }
    @Test void logoutOfSuccessorRejectsAncestorAccessToken() {
        successor.revoke(Instant.now(),null);
        assertThatThrownBy(()->jwt.parse(token)).isInstanceOf(JwtException.class);
    }
    @Test void missingSuccessorFailsClosed() {
        when(sessions.findForPushByTokenHash("successor-hash")).thenReturn(Optional.empty());
        assertThatThrownBy(()->jwt.parse(token)).isInstanceOf(JwtException.class);
    }
    @Test void successorWithDifferentBindingFailsClosed() {
        successor.setDpopJkt("another-binding");
        assertThatThrownBy(()->jwt.parse(token)).isInstanceOf(JwtException.class);
    }
    @Test void successorWithDifferentUserFailsClosed() {
        User other=new User();other.setId(UUID.randomUUID());other.setRole(UserRole.DOCTOR);other.setStatus(UserStatus.ACTIVE);
        successor.setUser(other);
        assertThatThrownBy(()->jwt.parse(token)).isInstanceOf(JwtException.class);
    }
    @Test void cyclicRotationFailsClosed() {
        successor.revoke(Instant.now(),"successor-hash");
        assertThatThrownBy(()->jwt.parse(token)).isInstanceOf(JwtException.class);
    }

    @Test void excessivelyDeepRotationChainFailsClosed() {
        RefreshToken current = successor;
        for (int i = 1; i <= 17; i++) {
            String nextHash = "hash-" + i;
            RefreshToken next = session(user, "binding");
            current.revoke(Instant.now(), nextHash);
            when(sessions.findForPushByTokenHash(nextHash)).thenReturn(Optional.of(next));
            current = next;
        }
        assertThatThrownBy(() -> jwt.parse(token)).isInstanceOf(JwtException.class);
    }
}
