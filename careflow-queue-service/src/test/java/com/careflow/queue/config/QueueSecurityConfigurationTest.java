package com.careflow.queue.config;

import com.careflow.common.exception.BusinessException;
import com.careflow.queue.client.AppointmentReceptionScheduleClient;
import com.careflow.queue.client.PatientIntakeClient;
import feign.RequestTemplate;
import feign.Target;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.web.context.request.RequestContextHolder;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertThrows;

class QueueSecurityConfigurationTest {
    private final QueueSecurityConfiguration configuration = new QueueSecurityConfiguration();

    @AfterEach
    void clearRequestContext() {
        RequestContextHolder.resetRequestAttributes();
    }

    @Test
    void allowsReadOnlyReceptionClosingTimeLookupWithoutUserRequest() {
        RequestContextHolder.resetRequestAttributes();

        assertDoesNotThrow(() -> configuration.authenticatedFeignRequests().apply(requestFor(
                AppointmentReceptionScheduleClient.class, "/{roomId}/closing-time")));
    }

    @Test
    void allowsResolvedReceptionClosingTimeLookupWithoutUserRequest() {
        RequestContextHolder.resetRequestAttributes();

        assertDoesNotThrow(() -> configuration.authenticatedFeignRequests().apply(requestFor(
                AppointmentReceptionScheduleClient.class, "/ROOM-01/closing-time")));
    }

    @Test
    void stillRequiresUserRequestForPatientFeignCalls() {
        RequestContextHolder.resetRequestAttributes();

        assertThrows(BusinessException.class, () -> configuration.authenticatedFeignRequests().apply(requestFor(
                PatientIntakeClient.class, "/patients/{patientId}")));
    }

    @Test
    void stillRequiresUserRequestForOtherAppointmentLookups() {
        RequestContextHolder.resetRequestAttributes();

        assertThrows(BusinessException.class, () -> configuration.authenticatedFeignRequests().apply(requestFor(
                AppointmentReceptionScheduleClient.class, "/{roomId}/schedule")));
    }

    @Test
    void stillRequiresUserRequestForNonGetReceptionClosingTimeCalls() {
        RequestContextHolder.resetRequestAttributes();

        assertThrows(BusinessException.class, () -> configuration.authenticatedFeignRequests().apply(requestFor(
                AppointmentReceptionScheduleClient.class, "/ROOM-01/closing-time", "POST")));
    }

    private static RequestTemplate requestFor(Class<?> clientType, String path) {
        return requestFor(clientType, path, "GET");
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    private static RequestTemplate requestFor(Class<?> clientType, String path, String method) {
        Target<?> target = new Target.HardCodedTarget((Class) clientType, "test-service", "http://localhost");
        return new RequestTemplate().feignTarget(target).method(method).uri(path);
    }
}
