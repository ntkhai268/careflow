package com.careflow.appointment.service;

import com.careflow.appointment.client.*;
import com.careflow.appointment.client.dto.*;
import com.careflow.appointment.dto.request.CreateAppointmentRequest;
import com.careflow.appointment.dto.request.WalkInReservationRequest;
import com.careflow.appointment.model.*;
import com.careflow.appointment.repository.*;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.security.PatientOwnershipClient;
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
import javax.sql.DataSource;
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Runs only against the explicitly named, disposable loopback database, never the shared DB. */
@EnabledIfEnvironmentVariable(named="R2_DB_TESTS",matches="1")
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class RoomSchedulingPostgresTest {
    AnnotationConfigApplicationContext context;
    AppointmentService bookings;RoomScheduleService schedules;JdbcTemplate jdbc;
    final LocalDate date=LocalDate.now(RoomScheduleService.ZONE).plusDays(5);
    static final UUID DOCTOR1=UUID.randomUUID(),DOCTOR2=UUID.randomUUID();
    @Configuration @EnableTransactionManagement @EnableJpaRepositories(basePackageClasses=AppointmentRepository.class)
    static class Config {
        @Bean DataSource dataSource(){
            var ds=new DriverManagerDataSource("jdbc:postgresql://127.0.0.1:15432/careflow_r2_appointment_test",System.getenv("R2_DB_USER"),System.getenv("R2_DB_PASSWORD"));
            Flyway.configure().dataSource(ds).locations("classpath:db/migration").load().migrate();return ds;
        }
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource ds){
            var factory=new LocalContainerEntityManagerFactoryBean();factory.setDataSource(ds);factory.setPackagesToScan("com.careflow.appointment.model");factory.setJpaVendorAdapter(new HibernateJpaVendorAdapter());factory.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto","validate","hibernate.physical_naming_strategy","org.hibernate.boot.model.naming.CamelCaseToUnderscoresNamingStrategy"));return factory;
        }
        @Bean PlatformTransactionManager transactionManager(EntityManagerFactory factory){return new JpaTransactionManager(factory);}
        @Bean JdbcTemplate jdbcTemplate(DataSource ds){return new JdbcTemplate(ds);}
        @Bean ObjectMapper json(){return new ObjectMapper().findAndRegisterModules();}
        @Bean DirectoryClient directory(){
            var directory=mock(DirectoryClient.class);AppointmentPricingFixture.priced(directory);
            when(directory.getDepartmentByCode("NOI_TONG_QUAT")).thenReturn(ApiResponse.success(DepartmentResponse.builder().id(Department.NOI_TONG_QUAT.getId()).code("NOI_TONG_QUAT").isActive(true).build()));
            when(directory.getAllRooms()).thenReturn(ApiResponse.success(List.of(room("ROOM-01"),room("ROOM-12"))));
            when(directory.getDoctorByUserId(DOCTOR1)).thenReturn(ApiResponse.success(doctor(DOCTOR1,"ROOM-01")));
            when(directory.getDoctors("NOI_TONG_QUAT")).thenReturn(ApiResponse.success(List.of(doctor(DOCTOR1,"ROOM-01"),doctor(DOCTOR2,"ROOM-12"))));
            return directory;
        }
        @Bean PatientClient patients(){
            var patients=mock(PatientClient.class);
            when(patients.getReceptionMinimum(any(),anyString())).thenAnswer(call ->
                    ApiResponse.success(new PatientClient.ReceptionPatient(call.getArgument(0),null,"Synthetic patient")));
            return patients;
        }
        static RoomResponse room(String id){return RoomResponse.builder().id(id).departmentCode("NOI_TONG_QUAT").displayName(id).roomType("CONSULTATION").isActive(true).build();}
        static DoctorProfileResponse doctor(UUID id,String room){return DoctorProfileResponse.builder().userId(id).fullName("Synthetic doctor").departmentCode("NOI_TONG_QUAT").assignedRoomId(room).isActive(true).build();}
        @Bean RoomScheduleService schedules(JdbcTemplate jdbc,ObjectMapper json,DirectoryClient directory){return new RoomScheduleService(jdbc,json,directory,5);}
        @Bean AppointmentCommandStore commands(JdbcTemplate jdbc){return new AppointmentCommandStore(jdbc);}
        @Bean WalkInReservationRepository walkIns(JdbcTemplate jdbc){return new WalkInReservationRepository(jdbc);}
        @Bean ReservationReconciliation reconciliation(WalkInReservationRepository reservations) {
            return new ReservationReconciliation(reservations, mock(org.springframework.amqp.rabbit.core.RabbitTemplate.class));
        }
        @Bean PatientOwnershipClient ownership(){return mock(PatientOwnershipClient.class);}
        @Bean AppointmentService bookings(AppointmentRepository repo,AppointmentSlotLockRepository locks,DirectoryClient directory,PatientClient patients,RoomScheduleService schedules,AppointmentCommandStore commands,WalkInReservationRepository walkIns){return new AppointmentService(repo,mock(AppointmentEventService.class),directory,patients,locks,mock(AppointmentConsultationClient.class),schedules,commands,walkIns);}
    }
    @BeforeAll void open(){context=new AnnotationConfigApplicationContext(Config.class);bookings=context.getBean(AppointmentService.class);schedules=context.getBean(RoomScheduleService.class);jdbc=context.getBean(JdbcTemplate.class);}
    @AfterAll void close(){if(context!=null)context.close();}
    @BeforeEach void clear(){jdbc.update("DELETE FROM appointment_booking_commands");jdbc.update("DELETE FROM appointment_walk_in_reservations");jdbc.update("DELETE FROM appointments");jdbc.update("DELETE FROM appointment_schedule_revisions");jdbc.update("DELETE FROM appointment_room_schedules");}
    RoomScheduleService.Definition definition(int capacity){return new RoomScheduleService.Definition(LocalDate.now(RoomScheduleService.ZONE),RoomScheduleService.ZONE.getId(),List.of(1,2,3,4,5,6,7),List.of(new RoomScheduleService.Window("08:00","09:00",30,capacity)),List.of());}
    RoomScheduleService.Definition definition(LocalDate effectiveFrom,int capacity,int onlineCapacity){return new RoomScheduleService.Definition(effectiveFrom,RoomScheduleService.ZONE.getId(),List.of(1,2,3,4,5,6,7),List.of(new RoomScheduleService.Window("08:00","09:00",30,capacity,onlineCapacity)),List.of());}
    CreateAppointmentRequest request(UUID patient){return CreateAppointmentRequest.builder().patientId(patient).patientName("Synthetic patient").department("NOI_TONG_QUAT").appointmentDate(date).timeSlot("08:00-08:30").build();}
    CreateAppointmentRequest appointmentRequest(LocalDate day,String timeSlot){return CreateAppointmentRequest.builder().patientId(UUID.randomUUID()).patientName("Synthetic patient").department("NOI_TONG_QUAT").appointmentDate(day).timeSlot(timeSlot).build();}
    void capacity(int capacity){for(String room:List.of("ROOM-01","ROOM-12"))schedules.save(room,new RoomScheduleService.Update(0,definition(capacity)),UUID.randomUUID());}
    @Test void scheduleSurvivesNewServiceAndHonorsWeekdaysAndExceptions(){
        var d=definition(2);d=new RoomScheduleService.Definition(d.effectiveFrom(),d.timeZone(),d.weekdays(),d.windows(),List.of(new RoomScheduleService.ExceptionDay(date,true,List.of())));
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,d),UUID.randomUUID());
        var fresh=new RoomScheduleService(jdbc,new ObjectMapper().findAndRegisterModules(),context.getBean(DirectoryClient.class),5);
        assertThat(fresh.get("ROOM-01").version()).isEqualTo(1);assertThat(fresh.slots("ROOM-01",date)).isEmpty();assertThat(fresh.slots("ROOM-01",date.plusDays(1))).hasSize(2);
        assertThatThrownBy(()->schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition(3)),UUID.randomUUID())).isInstanceOfSatisfying(BusinessException.class,e->assertThat(e.getStatus()).isEqualTo(409));
    }
    @Test void concurrentBookingsUseBothRoomsAndNeverExceedCapacity()throws Exception{
        capacity(2);var pool=Executors.newFixedThreadPool(8);
        try{
            var tasks=new ArrayList<Callable<Integer>>();for(int i=0;i<12;i++)tasks.add(()->{try{bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),UUID.randomUUID().toString(),null);return 201;}catch(BusinessException e){return e.getStatus();}});
            var results=pool.invokeAll(tasks);int success=0;for(var result:results){int status=result.get();assertThat(status).isIn(201,409);if(status==201)success++;}assertThat(success).isEqualTo(4);
        }finally{pool.shutdownNow();}
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointments",Integer.class)).isEqualTo(4);
        assertThat(jdbc.queryForList("SELECT count(*) AS total FROM appointments GROUP BY room_id",Integer.class)).containsExactlyInAnyOrder(2,2);
    }
    @Test void concurrentSamePatientCannotReserveTwoRooms()throws Exception{
        capacity(2);UUID patient=UUID.randomUUID();var pool=Executors.newFixedThreadPool(2);
        try{var outcomes=pool.invokeAll(List.<Callable<Integer>>of(()->book(patient),()->book(patient)));assertThat(outcomes.stream().map(f->{try{return f.get();}catch(Exception e){throw new RuntimeException(e);}}).toList()).containsExactlyInAnyOrder(201,409);}finally{pool.shutdownNow();}
    }
    int book(UUID patient){try{bookings.createAppointment(request(patient),UUID.randomUUID(),UUID.randomUUID().toString(),null);return 201;}catch(BusinessException e){return e.getStatus();}}
    @Test void lateAdmissionKeepsOneReservationAcrossDeskAndPatientRetries(){
        var today = date;
        var start = LocalTime.of(7, 0);
        var definition = new RoomScheduleService.Definition(today, RoomScheduleService.ZONE.getId(),
                List.of(1,2,3,4,5,6,7), List.of(new RoomScheduleService.Window(
                        start.toString(), start.plusHours(1).toString(), 30, 1)), List.of());
        schedules.save("ROOM-01", new RoomScheduleService.Update(0, definition), UUID.randomUUID());
        UUID owner = UUID.randomUUID(), patient = UUID.randomUUID(), entry = UUID.randomUUID();
        var request = CreateAppointmentRequest.builder().patientId(patient).patientName("Synthetic patient")
                .department("NOI_TONG_QUAT").appointmentDate(today).timeSlot(start+"-"+start.plusMinutes(30)).build();
        var id = bookings.createAppointment(request, owner, "admit", null, DOCTOR1).getId();
        var zone = RoomScheduleService.ZONE;
        var onTime = Clock.fixed(date.atTime(7,25).atZone(zone).toInstant(), zone);
        var beforeOpening = Clock.fixed(date.atTime(6,29).atZone(zone).toInstant(), zone);
        var opening = Clock.fixed(date.atTime(6,30).atZone(zone).toInstant(), zone);
        var early = bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", beforeOpening);
        assertThat(early.opensAt()).isEqualTo("06:30");
        assertThat(early.checkedInAt()).isNull();
        assertThat(bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", opening).checkedInAt())
                .isEqualTo(opening.instant());
        var boundary = Clock.fixed(date.atTime(7,30).atZone(zone).toInstant(), zone);
        var closed = Clock.fixed(date.atTime(22,9).atZone(zone).toInstant(), zone);
        assertThatThrownBy(() -> bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", closed))
                .isInstanceOfSatisfying(BusinessException.class, error -> assertThat(error.getStatus()).isEqualTo(409));
        assertThat(bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", onTime).reservationId()).isNull();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointment_walk_in_reservations", Integer.class)).isZero();
        var late = bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", boundary);
        assertThat(late.scheduledStartAt()).isEqualTo(boundary.instant());
        var retry = bookings.admitAt(id, patient, entry, "ROOM-01", UUID.randomUUID(), "STAFF", boundary);
        assertThat(late.reservationId()).isNotNull().isEqualTo(retry.reservationId());
        var rabbit = mock(org.springframework.amqp.rabbit.core.RabbitTemplate.class);
        var reconciler = new ReservationReconciliation(context.getBean(WalkInReservationRepository.class), rabbit);
        when(rabbit.convertSendAndReceive("", "queue.capacity.reconcile", late.reservationId().toString()))
                .thenReturn(null, "UNUSED");
        assertThat(reconciler.reconcile(late.reservationId())).isFalse();
        assertThat(jdbc.queryForObject("SELECT status FROM appointment_walk_in_reservations", String.class))
                .isEqualTo("HELD");
        assertThat(reconciler.reconcile(late.reservationId())).isTrue();
        assertThat(jdbc.queryForObject("SELECT status FROM appointment_walk_in_reservations", String.class))
                .isEqualTo("RELEASED");
        var replacement = bookings.admitAt(id, patient, entry, "ROOM-01", owner, "PATIENT", boundary);
        assertThat(replacement.reservationId()).isNotEqualTo(late.reservationId());
        when(rabbit.convertSendAndReceive("", "queue.capacity.reconcile", replacement.reservationId().toString()))
                .thenReturn(entry.toString());
        assertThat(reconciler.reconcile(replacement.reservationId())).isTrue();
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointment_walk_in_reservations WHERE status='COMMITTED' AND queue_entry_id=?", Integer.class, entry)).isOne();
    }

    @Test void walkInReservationSharesSlotCapacityWithAppointmentBookings()throws Exception{
        LocalDate today=LocalDate.now(RoomScheduleService.ZONE);
        LocalTime start=LocalTime.of(10,0);
        Instant testNow=today.atTime(9,0).atZone(RoomScheduleService.ZONE).toInstant();
        LocalTime end=start.plusMinutes(30);
        String startText=start.toString(),endText=end.toString();
        String slot=startText+"-"+start.plusMinutes(30);
        var definition=new RoomScheduleService.Definition(today,RoomScheduleService.ZONE.getId(),List.of(1,2,3,4,5,6,7),
                List.of(new RoomScheduleService.Window(startText,endText,30,2,1)),List.of());
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition),UUID.randomUUID());

        UUID actor=UUID.randomUUID(),walkInPatient=UUID.randomUUID();
        var request=new WalkInReservationRequest(walkInPatient,"NOI_TONG_QUAT","GENERAL_CONSULTATION",today,List.of("ROOM-01"),List.of());
        var held=atInstant(testNow,()->bookings.reserveWalkIn(request,actor,"ADMIN","walk-in-idempotency"));
        var retry=atInstant(testNow,()->bookings.reserveWalkIn(request,actor,"ADMIN","walk-in-idempotency"));
        assertThat(retry.reservationId()).isEqualTo(held.reservationId());
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointment_walk_in_reservations",Integer.class)).isEqualTo(1);

        var appointmentRequest=CreateAppointmentRequest.builder().patientId(UUID.randomUUID()).patientName("Synthetic patient")
                .department("NOI_TONG_QUAT").appointmentDate(today).timeSlot(slot).build();
        atInstant(testNow,()->bookings.createAppointment(appointmentRequest,UUID.randomUUID(),"walk-in-capacity",null,DOCTOR1));
        assertThatThrownBy(()->atInstant(testNow,()->bookings.reserveWalkIn(
                new WalkInReservationRequest(UUID.randomUUID(),"NOI_TONG_QUAT","GENERAL_CONSULTATION",today,List.of("ROOM-01"),List.of()),
                actor,"ADMIN","walk-in-over-capacity")))
                .isInstanceOfSatisfying(BusinessException.class,error->assertThat(error.getStatus()).isEqualTo(409));
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointments",Integer.class)).isEqualTo(1);

        atInstant(testNow,()->bookings.commitWalkInReservation(held.reservationId(),actor,"ADMIN",UUID.randomUUID()));
        assertThatThrownBy(()->bookings.releaseWalkInReservation(held.reservationId(),actor,"ADMIN"))
                .isInstanceOfSatisfying(BusinessException.class,error->assertThat(error.getStatus()).isEqualTo(409));
        assertThat(jdbc.queryForObject("SELECT status FROM appointment_walk_in_reservations WHERE reservation_id=?",String.class,held.reservationId()))
                .isEqualTo("COMMITTED");
    }
    @Test void concurrentWalkInAndAppointmentCannotExceedSharedSlotCapacity()throws Exception{
        LocalDate today=LocalDate.now(RoomScheduleService.ZONE);
        LocalTime start=LocalTime.of(10,0);
        Instant testNow=today.atTime(9,0).atZone(RoomScheduleService.ZONE).toInstant();
        String startText=start.toString(),endText=start.plusMinutes(30).toString();
        String slot=startText+"-"+endText;
        var definition=new RoomScheduleService.Definition(today,RoomScheduleService.ZONE.getId(),List.of(1,2,3,4,5,6,7),
                List.of(new RoomScheduleService.Window(startText,endText,30,3,2)),List.of());
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition),UUID.randomUUID());

        UUID actor=UUID.randomUUID();
        var gate=new CyclicBarrier(4);var pool=Executors.newFixedThreadPool(4);
        try{
            var outcomes=pool.invokeAll(List.<Callable<Integer>>of(
                    ()->atInstant(testNow,()->{gate.await();try{bookings.reserveWalkIn(new WalkInReservationRequest(UUID.randomUUID(),"NOI_TONG_QUAT","GENERAL_CONSULTATION",today,List.of("ROOM-01"),List.of()),actor,"ADMIN","walk-in-race-1");return 201;}catch(BusinessException error){return error.getStatus();}}),
                    ()->atInstant(testNow,()->{gate.await();try{bookings.reserveWalkIn(new WalkInReservationRequest(UUID.randomUUID(),"NOI_TONG_QUAT","GENERAL_CONSULTATION",today,List.of("ROOM-01"),List.of()),actor,"ADMIN","walk-in-race-2");return 201;}catch(BusinessException error){return error.getStatus();}}),
                    ()->atInstant(testNow,()->{gate.await();try{bookings.createAppointment(appointmentRequest(today,slot),UUID.randomUUID(),"appointment-race-1",null,DOCTOR1);return 201;}catch(BusinessException error){return error.getStatus();}}),
                    ()->atInstant(testNow,()->{gate.await();try{bookings.createAppointment(appointmentRequest(today,slot),UUID.randomUUID(),"appointment-race-2",null,DOCTOR1);return 201;}catch(BusinessException error){return error.getStatus();}})));
            var statuses=outcomes.stream().map(result->{try{return result.get();}catch(Exception error){throw new RuntimeException(error);}}).toList();
            assertThat(statuses).containsExactlyInAnyOrder(201,201,201,409);
        }finally{pool.shutdownNow();}
        int occupied=jdbc.queryForObject("SELECT count(*) FROM appointments WHERE room_id='ROOM-01'",Integer.class)
                +jdbc.queryForObject("SELECT count(*) FROM appointment_walk_in_reservations WHERE room_id='ROOM-01' AND status IN ('HELD','COMMITTED')",Integer.class);
        assertThat(occupied).isEqualTo(3);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointments WHERE room_id='ROOM-01'",Integer.class)).isEqualTo(2);
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointment_walk_in_reservations WHERE room_id='ROOM-01' AND status IN ('HELD','COMMITTED')",Integer.class)).isEqualTo(1);
    }

    private static <T> T atInstant(Instant instant, Callable<T> action) throws Exception {
        Clock fixedClock=Clock.fixed(instant,RoomScheduleService.ZONE);
        try (var mockedInstant = mockStatic(Instant.class, CALLS_REAL_METHODS);
             var mockedClock = mockStatic(Clock.class, CALLS_REAL_METHODS)) {
            mockedInstant.when(Instant::now).thenReturn(instant);
            mockedClock.when(() -> Clock.system(RoomScheduleService.ZONE))
                    .thenReturn(fixedClock);
            return action.call();
        }
    }
    @Test void onlineBookingsCannotConsumeCapacityReservedForReception(){
        for(String room:List.of("ROOM-01","ROOM-12"))
            schedules.save(room,new RoomScheduleService.Update(0,definition(date,3,2)),UUID.randomUUID());

        bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),"online-1",null,DOCTOR1);
        bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),"online-2",null,DOCTOR1);

        assertThatThrownBy(()->bookings.createAppointment(
                request(UUID.randomUUID()),UUID.randomUUID(),"online-3",null,DOCTOR1))
                .isInstanceOfSatisfying(BusinessException.class,error->assertThat(error.getStatus()).isEqualTo(409));
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointments WHERE room_id='ROOM-01'",Integer.class))
                .isEqualTo(2);
        var availability=bookings.getTimeSlotAvailability("NOI_TONG_QUAT",date).stream()
                .filter(slot->slot.getTimeSlot().equals("08:00-08:30")).findFirst().orElseThrow();
        assertThat(availability.getOnlineCapacity()).isEqualTo(4);
        assertThat(availability.getOnlineBookedCount()).isEqualTo(2);
        assertThat(availability.getOnlineRemaining()).isEqualTo(2);
    }
    @Test void legacyScheduleWithoutOnlineLimitPreservesItsConfiguredCapacity(){
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition(3)),UUID.randomUUID());
        jdbc.update("UPDATE appointment_room_schedules SET definition = definition #- '{windows,0,onlineCapacity}' WHERE room_id='ROOM-01'");

        assertThat(schedules.get("ROOM-01").definition().windows()).singleElement()
                .extracting(RoomScheduleService.Window::onlineCapacity).isEqualTo(3);
    }
    @Test void scheduleCannotReduceOnlineLimitBelowExistingBookings(){
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition(date,3,3)),UUID.randomUUID());
        bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),"online-existing-1",null,DOCTOR1);
        bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),"online-existing-2",null,DOCTOR1);

        assertThatThrownBy(()->schedules.save("ROOM-01",
                new RoomScheduleService.Update(1,definition(date,3,1)),UUID.randomUUID()))
                .isInstanceOfSatisfying(BusinessException.class,error->assertThat(error.getStatus()).isEqualTo(409));
        assertThat(schedules.get("ROOM-01").version()).isEqualTo(1);
    }
    @Test void receptionReserveOpensUnusedOnlineCapacityWhenSlotStarts(){
        schedules.save("ROOM-01",new RoomScheduleService.Update(0,definition(date,3,2)),UUID.randomUUID());
        bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),"online-before",null,DOCTOR1);
        var policy=new RoomSlotAllocationPolicy(context.getBean(AppointmentRepository.class),
                context.getBean(AppointmentSlotLockRepository.class),context.getBean(DirectoryClient.class),
                schedules,()->5,context.getBean(WalkInReservationRepository.class));
        var before=date.atTime(7,40).atZone(RoomScheduleService.ZONE).toInstant();
        var atStart=date.atTime(8,0).atZone(RoomScheduleService.ZONE).toInstant();

        assertThat(policy.walkInCapacityOptions(Department.NOI_TONG_QUAT,date,Set.of("ROOM-01"),before))
                .filteredOn(option->option.timeSlot().equals("08:00-08:30"))
                .singleElement().satisfies(option->assertThat(option.remaining()).isEqualTo(1));
        assertThat(policy.walkInCapacityOptions(Department.NOI_TONG_QUAT,date,Set.of("ROOM-01"),atStart))
                .filteredOn(option->option.timeSlot().equals("08:00-08:30"))
                .singleElement().satisfies(option->assertThat(option.remaining()).isEqualTo(2));
    }
    @Test void durableCommandReplaysAfterNewServiceAndRejectsChangedPayload(){
        capacity(2);UUID owner=UUID.randomUUID(),patient=UUID.randomUUID();String key=UUID.randomUUID().toString();var first=bookings.createAppointment(request(patient),owner,null,key);
        var fresh=new AppointmentService(context.getBean(AppointmentRepository.class),mock(AppointmentEventService.class),context.getBean(DirectoryClient.class),mock(PatientClient.class),context.getBean(AppointmentSlotLockRepository.class),mock(AppointmentConsultationClient.class),schedules,new AppointmentCommandStore(jdbc));
        var tx=new org.springframework.transaction.support.TransactionTemplate(context.getBean(PlatformTransactionManager.class));
        var replay=tx.execute(t->fresh.createAppointment(request(patient),owner,null,key));assertThat(replay.getId()).isEqualTo(first.getId());
        assertThatThrownBy(()->tx.execute(t->fresh.createAppointment(request(UUID.randomUUID()),owner,null,key))).isInstanceOfSatisfying(BusinessException.class,e->assertThat(e.getStatus()).isEqualTo(409));
        assertThat(jdbc.queryForObject("SELECT count(*) FROM appointments",Integer.class)).isEqualTo(1);
    }
    @Test void scheduleCannotRemoveOrShrinkAnExistingReservation(){
        capacity(2);var booked=bookings.createAppointment(request(UUID.randomUUID()),UUID.randomUUID(),UUID.randomUUID().toString(),null);
        var d=definition(2);var closed=new RoomScheduleService.Definition(d.effectiveFrom(),d.timeZone(),d.weekdays(),d.windows(),List.of(new RoomScheduleService.ExceptionDay(date,true,List.of())));
        assertThatThrownBy(()->schedules.save(booked.getRoomId(),new RoomScheduleService.Update(1,closed),UUID.randomUUID())).isInstanceOfSatisfying(BusinessException.class,e->assertThat(e.getStatus()).isEqualTo(409));
        assertThat(schedules.get(booked.getRoomId()).version()).isEqualTo(1);assertThat(jdbc.queryForObject("SELECT status FROM appointments WHERE id=?",String.class,booked.getId())).isEqualTo("CONFIRMED");
    }
}
