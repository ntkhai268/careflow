package com.careflow.queue.service;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.security.PatientOwnershipClient;
import com.careflow.queue.client.*;
import com.careflow.queue.client.dto.DoctorAssignmentResponse;
import com.careflow.queue.domain.*;
import com.careflow.queue.dto.*;
import com.careflow.queue.repository.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityManagerFactory;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.context.annotation.*;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.EnableTransactionManagement;
import org.springframework.transaction.support.TransactionTemplate;
import javax.sql.DataSource;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.any;

@EnabledIfEnvironmentVariable(named="R2_DB_TESTS",matches="1")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class RoomQueuePostgresTest {
    @Test void doctorCanCallNextBeforeAssignedTime() {
        var entry = issue("R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '2 hours' WHERE id=?", entry.entryId());
        var called = queues.callNextInRoom("R2-ROOM-01", ACTOR, "DOCTOR", UUID.randomUUID().toString(), null).orElseThrow();
        assertThat(called.entryId()).isEqualTo(entry.entryId());
        assertThat(called.queueStatus()).isEqualTo(QueueStatus.CALLED);
    }

    @Test void doctorCanCallSpecificEntryBeforeAssignedTime() {
        var entry = issue("R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '2 hours' WHERE id=?", entry.entryId());
        assertThat(queues.call(entry.entryId(), ACTOR, "DOCTOR", UUID.randomUUID().toString(), null).queueStatus())
                .isEqualTo(QueueStatus.CALLED);
    }

    @Test void lateArrivalRemainsMarkedWhenAdmissionUsesOriginalBooking() {
        var entry = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()-interval '1 hour', time_slot='10:00-10:30' WHERE id=?", entry.getId());
        var qr = context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN", queues.businessDate(), "MORNING").token();
        assertThat(check(entry, qr)).isEqualTo(200);
        assertThat(jdbc.queryForObject("SELECT late_check_in FROM queue.queue_entries WHERE id=?", Boolean.class, entry.getId())).isTrue();
    }

    private List<Integer> race(Runnable left, Runnable right) throws Exception {
        var gate = new CyclicBarrier(2);
        var pool = Executors.newFixedThreadPool(2);
        try {
            var tasks = List.of(left, right).stream().<Callable<Integer>>map(action -> () -> {
                gate.await(5, TimeUnit.SECONDS);
                try { action.run(); return 200; }
                catch (BusinessException e) { return e.getStatus(); }
            }).toList();
            var results = pool.invokeAll(tasks, 15, TimeUnit.SECONDS);
            return List.of(results.get(0).get(), results.get(1).get());
        } finally {
            pool.shutdownNow();
        }
    }

    @Test void reconciliationCannotReleaseAnIssuedTicketOrIssueAfterNegativeProof() {
        var reservation = UUID.randomUUID();
        var request = intake(UUID.randomUUID(), "R2-ROOM-01");
        var issued = queues.manualIntake(request, ACTOR, "issued", null, "Synthetic patient",
                "07:00-07:30", Instant.now(), reservation);
        assertThat(policies.reconcileReservation(reservation.toString())).isEqualTo(issued.entryId().toString());
        var orphan = UUID.randomUUID();
        assertThat(policies.reconcileReservation(orphan.toString())).isEqualTo("UNUSED");
        assertThat(policies.reconcileReservation(orphan.toString())).isEqualTo("UNUSED");
        denied(409, () -> queues.manualIntake(intake(UUID.randomUUID(), "R2-ROOM-01"), ACTOR,
                "delayed", null, "Synthetic patient", "07:00-07:30", Instant.now(), orphan));
        assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.queue_entries", Integer.class)).isOne();
    }

    @Test void twoAssignedDoctorsCanOnlyCallTheSameTicketOnce() throws Exception {
        UUID other = UUID.randomUUID();
        var assignment = new DoctorAssignmentResponse();
        assignment.setUserId(other);
        assignment.setAssignedRoomId("R2-ROOM-01");
        assignment.setIsActive(true);
        when(context.getBean(DirectoryClient.class).getDoctorByUserId(other)).thenReturn(ApiResponse.success(assignment));
        var id = issue("R2-ROOM-01").entryId();
        var results = race(
                () -> queues.call(id, ACTOR, "DOCTOR", UUID.randomUUID().toString(), null),
                () -> queues.call(id, other, "DOCTOR", UUID.randomUUID().toString(), null));
        assertThat(results).containsExactlyInAnyOrder(200, 409);
        assertSingleCall(id);
    }

    private void assertSingleCall(UUID id) {
        assertThat(jdbc.queryForObject("SELECT call_attempts FROM queue.queue_entries WHERE id=? AND status='CALLED'",
                Integer.class, id)).isOne();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.outbox_events WHERE aggregate_id=? AND event_type='PatientCalled'",
                Integer.class, id)).isOne();
    }

    @Test void acceptingInvitationAsSlotOpensCannotLeaveAPendingOfferAfterCall() throws Exception {
        var id = issue("R2-ROOM-01").entryId();
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '6 minutes' WHERE id=?", id);
        var invitations = context.getBean(EarlyInvitationService.class);
        invitations.invite("R2-ROOM-01", id, ACTOR, "DOCTOR", null);
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()-interval '1 second' WHERE id=?", id);
        var results = race(
                () -> queues.call(id, ACTOR, "DOCTOR", UUID.randomUUID().toString(), null),
                () -> invitations.respond(id, OWNER, true));
        assertThat(results.get(0)).isEqualTo(200);
        assertThat(results.get(1)).isIn(200,409);
        assertSingleCall(id);
        assertThat(jdbc.queryForObject("SELECT early_invitation_status FROM queue.queue_entries WHERE id=?",
                String.class, id)).isIn("ACCEPTED", "EXPIRED");
    }

    @Test void automaticCallRacingDeclineClosesTheInvitationExactlyOnce() throws Exception {
        var id = issue("R2-ROOM-01").entryId();
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '6 minutes' WHERE id=?", id);
        var invitations = context.getBean(EarlyInvitationService.class);
        invitations.invite("R2-ROOM-01", id, ACTOR, "DOCTOR", null);
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()-interval '1 second' WHERE id=?", id);
        var results = race(
                () -> queues.callNextInRoom("R2-ROOM-01", ACTOR, "DOCTOR", UUID.randomUUID().toString(), null).orElseThrow(),
                () -> invitations.respond(id, OWNER, false));
        assertThat(results.get(0)).isEqualTo(200);
        assertThat(results.get(1)).isIn(200, 409);
        assertSingleCall(id);
        assertThat(jdbc.queryForObject("SELECT early_invitation_status FROM queue.queue_entries WHERE id=?",
                String.class, id)).isIn("DECLINED", "EXPIRED");
    }

    @Test void automaticCallClosesPendingInvitationForAnotherTicketInTheRoom() {
        var invited = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET status='CHECKED_IN', checked_in_at=now(), " +
                "scheduled_start_at=now()+interval '6 minutes' WHERE id=?", invited.getId());
        context.getBean(EarlyInvitationService.class).invite("R2-ROOM-01", invited.getId(), ACTOR, "DOCTOR", null);

        var due = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET status='CHECKED_IN', checked_in_at=now(), " +
                "scheduled_start_at=now()-interval '1 second' WHERE id=?", due.getId());

        var called = queues.callNextInRoom("R2-ROOM-01", ACTOR, "DOCTOR", UUID.randomUUID().toString(), null)
                .orElseThrow();

        assertThat(called.entryId()).isEqualTo(due.getId());
        assertThat(jdbc.queryForObject("SELECT early_invitation_status FROM queue.queue_entries WHERE id=?",
                String.class, invited.getId())).isEqualTo("EXPIRED");
    }

    @Test void manualCallClosesPendingInvitationForAnotherTicketInTheRoom() {
        var invited = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET status='CHECKED_IN', checked_in_at=now(), " +
                "scheduled_start_at=now()+interval '6 minutes' WHERE id=?", invited.getId());
        context.getBean(EarlyInvitationService.class).invite("R2-ROOM-01", invited.getId(), ACTOR, "DOCTOR", null);

        var due = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        jdbc.update("UPDATE queue.queue_entries SET status='CHECKED_IN', checked_in_at=now(), " +
                "scheduled_start_at=now()-interval '1 second' WHERE id=?", due.getId());

        var called = queues.call(due.getId(), ACTOR, "DOCTOR", UUID.randomUUID().toString(), null);

        assertThat(called.queueStatus()).isEqualTo(QueueStatus.CALLED);
        assertThat(jdbc.queryForObject("SELECT early_invitation_status FROM queue.queue_entries WHERE id=?",
                String.class, invited.getId())).isEqualTo("EXPIRED");
    }

    @Test void absentPatientCannotBeInvitedUntilReturning() {
        var id = issue("R2-ROOM-01").entryId();
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '6 minutes' WHERE id=?", id);
        var invitations = context.getBean(EarlyInvitationService.class);
        denied(403, () -> invitations.presence(id, UUID.randomUUID(), false));
        assertThat(invitations.presence(id, OWNER, false).temporarilyAway()).isTrue();
        assertThat(invitations.candidate("R2-ROOM-01", ACTOR, "DOCTOR")).isNull();
        denied(409, () -> invitations.invite("R2-ROOM-01", id, ACTOR, "DOCTOR", null));
        jdbc.update("UPDATE queue.queue_entries SET away_since=now()-interval '3 minutes',eligible_since_at=now()-interval '4 minutes' WHERE id=?", id);
        assertThat(invitations.presence(id, OWNER, true).temporarilyAway()).isFalse();
        assertThat(invitations.candidate("R2-ROOM-01", ACTOR, "DOCTOR").entryId()).isEqualTo(id);
        var entry = context.getBean(QueueEntryRepository.class).findById(id).orElseThrow();
        assertThat(Duration.between(entry.getEligibleSinceAt(), Instant.now()).toSeconds()).isBetween(59L, 63L);
    }

    @Test void walkInOvertakesUpcomingAppointmentAtFortyFiveMinutes() {
        var x = issue("R2-ROOM-01").entryId();
        var d = scheduled(UUID.randomUUID(), "R2-ROOM-01").getId();
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '6 minutes', status='CHECKED_IN', checked_in_at=now(), eligible_since_at=now() WHERE id=?", d);
        jdbc.update("UPDATE queue.queue_entries SET scheduled_start_at=now()+interval '6 minutes', eligible_since_at=now()-interval '39 minutes' WHERE id=?", x);
        var invitations = context.getBean(EarlyInvitationService.class);
        assertThat(invitations.candidate("R2-ROOM-01", ACTOR, "DOCTOR").entryId()).isEqualTo(d);
        jdbc.update("UPDATE queue.queue_entries SET eligible_since_at=now()-interval '45 minutes' WHERE id=?", x);
        assertThat(invitations.candidate("R2-ROOM-01", ACTOR, "DOCTOR").entryId()).isEqualTo(x);
        invitations.invite("R2-ROOM-01", x, ACTOR, "DOCTOR", null);
        denied(403, () -> invitations.respond(x, UUID.randomUUID(), true));
        assertThat(invitations.respond(x, OWNER, false).callAttempts()).isZero();
        assertThat(invitations.candidate("R2-ROOM-01", ACTOR, "DOCTOR").entryId()).isEqualTo(d);
    }

    @Test void twoReviewBatchesPreserveHistoryAndIgnoreReplayedOrders() {
        var initial = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        var consultation = UUID.randomUUID();
        jdbc.update("UPDATE queue.queue_entries SET consultation_id=?,status='COMPLETED' WHERE id=?",
                consultation, initial.getId());
        var entries = context.getBean(QueueEntryRepository.class);
        var consumer = new com.careflow.queue.messaging.LabResultEventConsumer(
                context.getBean(ProcessedEventRepository.class), entries, queues);
        java.util.function.Consumer<UUID> publish = batch -> tx.executeWithoutResult(status -> {
            var payload = new ObjectMapper().createObjectNode()
                    .put("consultationId", consultation.toString())
                    .put("patientId", initial.getPatientId().toString())
                    .put("sourceQueueEntryId", initial.getId().toString())
                    .put("reviewBatchId", batch.toString());
            consumer.consume(new com.careflow.common.event.EventEnvelope(UUID.randomUUID(),
                    "AllRequiredResultsAvailable", 1, UUID.randomUUID(), 1, Instant.now(), "lab-service", "test", payload));
        });
        UUID first = UUID.randomUUID(), second = UUID.randomUUID();
        publish.accept(first);
        jdbc.update("UPDATE queue.queue_entries SET status='COMPLETED' WHERE consultation_id=? AND consultation_phase='RESULT_REVIEW'", consultation);
        publish.accept(first);
        assertThat(entries.countByConsultationIdAndConsultationPhase(consultation, ConsultationPhase.RESULT_REVIEW)).isOne();
        publish.accept(second);
        publish.accept(first);
        publish.accept(second);
        assertThat(entries.countByConsultationIdAndConsultationPhase(consultation, ConsultationPhase.RESULT_REVIEW)).isEqualTo(2);
        var latest = entries.findByConsultationIdAndQueueTypeAndConsultationPhase(
                consultation, QueueType.CONSULTATION, ConsultationPhase.RESULT_REVIEW).orElseThrow();
        assertThat(latest.getStatus()).isEqualTo(QueueStatus.QUEUED);
        assertThat(latest.getQueueNumber()).isEqualTo(initial.getQueueNumber() + "-R2");
    }

    @Test void qrAndDeskShareOneCheckInTimestampAndOneEvent() throws Exception {
        var entry = scheduled(UUID.randomUUID(), "R2-ROOM-01");
        var qr = context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN", queues.businessDate(), "MORNING").token();
        var times = new ConcurrentLinkedQueue<Instant>();
        var results = race(
                () -> times.add(queues.checkIn(new CheckInRequest(null,null,null,null,null,
                        entry.getAppointmentId(),qr,10.7769,106.7009,5.0),OWNER,"PATIENT",null).checkedInAt()),
                () -> times.add(queues.checkIn(new CheckInRequest(null,entry.getQueueNumber(),"R2-ROOM-01",null,null),
                        ACTOR,"ADMIN",null).checkedInAt()));
        assertThat(results).containsExactly(200,200);
        assertThat(times).hasSize(2);
        assertThat(times.stream().map(Instant::toEpochMilli).distinct().count()).isOne();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.outbox_events WHERE aggregate_id=? AND event_type='PatientCheckedIn'",
                Integer.class, entry.getId())).isOne();
    }
    static final UUID DEPT=UUID.randomUUID(),OWNER=UUID.randomUUID(),ACTOR=UUID.randomUUID();
    AnnotationConfigApplicationContext context;QueueManagementService queues;QueueRoomConfigurationService policies;QueueNoShowService noShows;JdbcTemplate jdbc;TransactionTemplate tx;
    @Configuration @EnableTransactionManagement @EnableJpaRepositories(basePackageClasses=QueueConfigRepository.class)
    static class Config {
        @Bean DataSource dataSource(){var ds=new DriverManagerDataSource("jdbc:postgresql://127.0.0.1:15432/careflow_r2_queue_test",System.getenv("R2_DB_USER"),System.getenv("R2_DB_PASSWORD"));Flyway.configure().dataSource(ds).schemas("queue").defaultSchema("queue").locations("classpath:db/migration").load().migrate();return ds;}
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource ds){var f=new LocalContainerEntityManagerFactoryBean();f.setDataSource(ds);f.setPackagesToScan("com.careflow.queue.domain");f.setJpaVendorAdapter(new HibernateJpaVendorAdapter());f.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto","validate","hibernate.physical_naming_strategy","org.hibernate.boot.model.naming.CamelCaseToUnderscoresNamingStrategy"));return f;}
        @Bean PlatformTransactionManager transactionManager(EntityManagerFactory f){return new JpaTransactionManager(f);}
        @Bean JdbcTemplate jdbc(DataSource ds){return new JdbcTemplate(ds);}
        @Bean ObjectMapper json(){return new ObjectMapper().findAndRegisterModules();}
        @Bean ReceptionRoomClient rooms(){var d=mock(ReceptionRoomClient.class);when(d.rooms()).thenReturn(ApiResponse.success(List.of(new ReceptionRoomClient.ReceptionRoom("R2-ROOM-01","CONSULTATION",true,"NOI_TONG_QUAT"),new ReceptionRoomClient.ReceptionRoom("R2-ROOM-02","CONSULTATION",true,"NOI_TONG_QUAT"))));when(d.department("NOI_TONG_QUAT")).thenReturn(ApiResponse.success(new ReceptionRoomClient.Department(DEPT,"NOI_TONG_QUAT","Synthetic department",true)));return d;}
        @Bean DirectoryClient directory(){var d=mock(DirectoryClient.class);var a=new DoctorAssignmentResponse();a.setUserId(ACTOR);a.setAssignedRoomId("R2-ROOM-01");a.setIsActive(true);when(d.getDoctorByUserId(ACTOR)).thenReturn(ApiResponse.success(a));return d;}
        @Bean AppointmentCapacityClient capacity(){
            var client = mock(AppointmentCapacityClient.class);
            when(client.admit(any(), any())).thenAnswer(invocation -> ApiResponse.success(
                    new AppointmentCapacityClient.Admission(java.time.Instant.now(), null, null, null)));
            return client;
        }
        @Bean EarlyInvitationService invitations(QueueConfigRepository configs, QueueEntryRepository entries,
                                                DirectoryClient directory, QueueEventService events) {
            return new EarlyInvitationService(configs, entries, directory, events);
        }
        @Bean PatientOwnershipClient owners(){var c=mock(PatientOwnershipClient.class);when(c.owner(any())).thenReturn(OWNER);return c;}
        @Bean QrTokenService qr(){return new QrTokenService(UUID.randomUUID()+UUID.randomUUID().toString(),"Asia/Ho_Chi_Minh");}
        @Bean QueueRoomConfigurationService policies(QueueConfigRepository r,ReceptionRoomClient d,JdbcTemplate j,ObjectMapper m){return new QueueRoomConfigurationService(r,d,j,m);}
        @Bean QueueEventService events(OutboxEventRepository r,ObjectMapper m){return new QueueEventService(r,m);}
        @Bean QueueManagementService queues(QueueConfigRepository c,QueueNumberSequenceRepository n,ServicePointSequenceRepository s,QueueEntryRepository e,IdempotencyRecordRepository i,QueueEventService events,QrTokenService qr,DirectoryClient d){return new QueueManagementService(c,n,s,e,i,events,qr,"Asia/Ho_Chi_Minh",d);}
        @Bean QueueNoShowService noShows(QueueConfigRepository c,QueueEntryRepository e,QueueEventService events){return new QueueNoShowService(c,e,events);}
    }
    @BeforeAll void open(){context=new AnnotationConfigApplicationContext(Config.class);queues=context.getBean(QueueManagementService.class);policies=context.getBean(QueueRoomConfigurationService.class);noShows=context.getBean(QueueNoShowService.class);jdbc=context.getBean(JdbcTemplate.class);tx=new TransactionTemplate(context.getBean(PlatformTransactionManager.class));}
    @AfterAll void close(){if(context!=null)context.close();}
    @BeforeEach void clear(){jdbc.update("DELETE FROM queue.idempotency_records");jdbc.update("DELETE FROM queue.queue_entries");jdbc.update("DELETE FROM queue.queue_number_sequences");jdbc.update("DELETE FROM queue.room_policy_audit");jdbc.update("DELETE FROM queue.queue_configs");}
    ManualIntakeRequest intake(UUID patient,String room){return new ManualIntakeRequest(patient,OWNER,DEPT,PriorityLevel.WALK_IN,room,"GENERAL_CONSULTATION");}
    QueueEntryResponse issue(String room){return queues.manualIntake(intake(UUID.randomUUID(),room),ACTOR,UUID.randomUUID().toString(),null,"Synthetic Patient");}
    void denied(int code,Runnable action){assertThatThrownBy(action::run).isInstanceOfSatisfying(BusinessException.class,e->assertThat(e.getStatus()).isEqualTo(code));}
    @Test void independentRoomsShareDepartmentWithoutSharingQueueOrPolicy(){var a=issue("R2-ROOM-01");var b=issue("R2-ROOM-02");assertThat(a.departmentId()).isEqualTo(b.departmentId());assertThat(a.roomCode()).isNotEqualTo(b.roomCode());assertThat(queues.roomDashboard("R2-ROOM-01").entries()).extracting(QueueEntryResponse::entryId).containsExactly(a.entryId());var saved=policies.save("R2-ROOM-01",new QueueRoomConfigurationService.Policy(0,25,5,MissedPolicy.REQUIRE_MANUAL,true),ACTOR);assertThat(saved.version()).isEqualTo(1);assertThat(policies.get("R2-ROOM-02").config().avgConsultationMinutes()).isEqualTo(15);denied(409,()->policies.save("R2-ROOM-01",new QueueRoomConfigurationService.Policy(0,15,2,MissedPolicy.REQUEUE_BACK,true),ACTOR));}
    @Test void concurrentReceptionRetryProducesOneNumberAndOneEvent()throws Exception{UUID patient=UUID.randomUUID();String key=UUID.randomUUID().toString();var pool=Executors.newFixedThreadPool(2);try{var results=pool.invokeAll(List.<Callable<UUID>>of(()->queues.manualIntake(intake(patient,"R2-ROOM-01"),ACTOR,key,null,"Synthetic Patient").entryId(),()->queues.manualIntake(intake(patient,"R2-ROOM-01"),ACTOR,key,null,"Synthetic Patient").entryId()));assertThat(results.get(0).get()).isEqualTo(results.get(1).get());}finally{pool.shutdownNow();}assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.queue_entries",Integer.class)).isEqualTo(1);assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.outbox_events WHERE aggregate_id IN (SELECT id FROM queue.queue_entries)",Integer.class)).isEqualTo(1);}
    @Test void anotherRoomCannotIssueSecondActiveVisitForSamePatient(){UUID patient=UUID.randomUUID();queues.manualIntake(intake(patient,"R2-ROOM-01"),ACTOR,UUID.randomUUID().toString(),null,"Synthetic Patient");denied(409,()->queues.manualIntake(intake(patient,"R2-ROOM-02"),ACTOR,UUID.randomUUID().toString(),null,"Synthetic Patient"));}
    @Test void missedRecallManualRequeuePreservesLaneAndCanBeCalledAgain(){var entry=issue("R2-ROOM-01");policies.save("R2-ROOM-01",new QueueRoomConfigurationService.Policy(0,15,3,MissedPolicy.REQUIRE_MANUAL,true),ACTOR);queues.call(entry.entryId(),ACTOR,"DOCTOR",UUID.randomUUID().toString(),null);denied(409,()->queues.miss(entry.entryId(),null));queues.recall(entry.entryId(),ACTOR,null);queues.recall(entry.entryId(),ACTOR,null);queues.miss(entry.entryId(),null);assertThat(queues.roomDashboard("R2-ROOM-01").entries()).extracting(QueueEntryResponse::queueStatus).contains(QueueStatus.MISSED);denied(400,()->queues.requeue(entry.entryId(),new RequeueRequest(null),null));var requeued=queues.requeue(entry.entryId(),new RequeueRequest(RequeueRequest.Position.FRONT),null);assertThat(requeued.queueStatus()).isEqualTo(QueueStatus.CHECKED_IN);assertThat(requeued.callAttempts()).isZero();assertThat(queues.call(entry.entryId(),ACTOR,"DOCTOR",UUID.randomUUID().toString(),null).queueStatus()).isEqualTo(QueueStatus.CALLED);}
    @Test void calledWalkInHasVerifiedClinicalContextButUnassignedDoctorCannotReadIt(){var entry=issue("R2-ROOM-01");queues.call(entry.entryId(),ACTOR,"DOCTOR",UUID.randomUUID().toString(),null);var clinical=queues.clinicalContext(entry.entryId(),ACTOR,"DOCTOR");assertThat(clinical.appointmentId()).isNull();assertThat(clinical.patientName()).isEqualTo("Synthetic Patient");denied(403,()->queues.clinicalContext(entry.entryId(),UUID.randomUUID(),"DOCTOR"));}
    @Test void twoFutureTicketsAreAllowedButConcurrentCheckInActivatesOnlyOne()throws Exception{
        UUID patient=UUID.randomUUID();var a=scheduled(patient,"R2-ROOM-01");var b=scheduled(patient,"R2-ROOM-02");String qr=context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN",queues.businessDate(),"MORNING").token();var pool=Executors.newFixedThreadPool(2);
        try{var results=pool.invokeAll(List.<Callable<Integer>>of(()->check(a,qr),()->check(b,qr)));assertThat(List.of(results.get(0).get(),results.get(1).get())).containsExactlyInAnyOrder(200,409);}finally{pool.shutdownNow();}
        assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.queue_entries WHERE status='CHECKED_IN'",Integer.class)).isEqualTo(1);
    }
    @Test void noShowOnlyClosesUncheckedAppointmentAndWritesOneOutboxEvent(){
        var unchecked=scheduled(UUID.randomUUID(),"R2-ROOM-01");
        var checkedIn=scheduled(UUID.randomUUID(),"R2-ROOM-01");
        String qr=context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN",queues.businessDate(),"MORNING").token();
        assertThat(check(checkedIn,qr)).isEqualTo(200);

        UUID configId=context.getBean(QueueConfigRepository.class).findByRoomCode("R2-ROOM-01").orElseThrow().getId();
        assertThat(noShows.markWaitingAppointmentsNoShow(configId,queues.businessDate())).isEqualTo(1);
        assertThat(noShows.markWaitingAppointmentsNoShow(configId,queues.businessDate())).isZero();
        assertThat(jdbc.queryForObject("SELECT status FROM queue.queue_entries WHERE id=?",String.class,unchecked.getId())).isEqualTo("NO_SHOW");
        assertThat(jdbc.queryForObject("SELECT status FROM queue.queue_entries WHERE id=?",String.class,checkedIn.getId())).isEqualTo("CHECKED_IN");
        assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.outbox_events WHERE aggregate_id=? AND event_type='QueueEntryNoShow'",Integer.class,unchecked.getId())).isEqualTo(1);
    }
    @Test void concurrentNoShowAndCheckInLeaveOneConsistentFinalState()throws Exception{
        var entry=scheduled(UUID.randomUUID(),"R2-ROOM-01");
        String qr=context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN",queues.businessDate(),"MORNING").token();
        UUID configId=context.getBean(QueueConfigRepository.class).findByRoomCode("R2-ROOM-01").orElseThrow().getId();
        var gate=new CyclicBarrier(2);var pool=Executors.newFixedThreadPool(2);
        try{
            var outcomes=pool.invokeAll(List.<Callable<Integer>>of(
                    ()->{gate.await();return noShows.markWaitingAppointmentsNoShow(configId,queues.businessDate());},
                    ()->{gate.await();return check(entry,qr);}));
            int marked=outcomes.get(0).get(),checkedIn=outcomes.get(1).get();
            String finalStatus=jdbc.queryForObject("SELECT status FROM queue.queue_entries WHERE id=?",String.class,entry.getId());
            assertThat(finalStatus).isIn("NO_SHOW","CHECKED_IN");
            assertThat((finalStatus.equals("NO_SHOW")?1:0)).isEqualTo(marked);
            assertThat((finalStatus.equals("CHECKED_IN")?200:409)).isEqualTo(checkedIn);
            assertThat(jdbc.queryForObject("SELECT count(*) FROM queue.outbox_events WHERE aggregate_id=? AND event_type='QueueEntryNoShow'",Integer.class,entry.getId())).isEqualTo(marked);
        }finally{pool.shutdownNow();}
    }
    @Test void pausingReceptionKeepsBookedTicketsButBlocksNewCheckInAndWalkIn(){
        var active=issue("R2-ROOM-01");policies.save("R2-ROOM-01",new QueueRoomConfigurationService.Policy(0,15,3,MissedPolicy.REQUEUE_BACK,false),ACTOR);
        assertThat(queues.roomDashboard("R2-ROOM-01").receptionActive()).isFalse();
        assertThat(queues.roomDashboard("R2-ROOM-01").entries()).extracting(QueueEntryResponse::entryId).contains(active.entryId());
        denied(409,()->queues.call(active.entryId(),ACTOR,"DOCTOR",UUID.randomUUID().toString(),null));
        UUID patient=UUID.randomUUID();QueueEntry entry=tx.execute(t->{var config=queues.requireScheduledRoom("R2-ROOM-01",DEPT);assertThat(config.isActive()).isFalse();var booked=queues.createAppointmentEntry(config,queues.businessDate(),LocalTime.of(15,0),"15:00-15:30","NOI_TONG_QUAT","R2-ROOM-01",UUID.randomUUID(),patient,OWNER);return context.getBean(QueueEntryRepository.class).saveAndFlush(booked);});
        String qr=context.getBean(QrTokenService.class).issueHospitalQr("HOSPITAL-MAIN",queues.businessDate(),"MORNING").token();assertThat(check(entry,qr)).isEqualTo(409);
        denied(409,()->issue("R2-ROOM-01"));assertThat(queues.appointmentStatus(entry.getAppointmentId(),OWNER,"PATIENT").queueStatus()).isEqualTo(QueueStatus.WAITING);
    }
    QueueEntry scheduled(UUID patient,String room){return tx.execute(t->{var config=policies.ensure(room,DEPT);var entry=queues.createAppointmentEntry(config,queues.businessDate(),LocalTime.of(15,0),"15:00-15:30","NOI_TONG_QUAT",room,UUID.randomUUID(),patient,OWNER);return context.getBean(QueueEntryRepository.class).saveAndFlush(entry);});}
    int check(QueueEntry e,String qr){try{queues.checkIn(new CheckInRequest(null,null,null,null,null,e.getAppointmentId(),qr,10.7769,106.7009,5.0),OWNER,"PATIENT",null);return 200;}catch(BusinessException error){return error.getStatus();}}
}
