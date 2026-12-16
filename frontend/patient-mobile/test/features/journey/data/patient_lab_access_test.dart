import 'package:careflow_patient/features/journey/data/backend_journey_repository.dart';
import 'package:careflow_patient/features/journey/domain/journey_models.dart'
    show JourneyStatus;
import 'package:careflow_patient/models/appointment.dart';
import 'package:careflow_patient/models/queue.dart';
import 'package:careflow_patient/services/appointment_service.dart';
import 'package:careflow_patient/services/consultation_service.dart';
import 'package:careflow_patient/services/lab_service.dart';
import 'package:careflow_patient/services/notification_service.dart';
import 'package:careflow_patient/services/prescription_service.dart';
import 'package:careflow_patient/services/queue_service.dart';
import 'package:flutter_test/flutter_test.dart';

final appointment = Appointment(
  id: 'apt-1',
  patientId: 'patient-1',
  department: 'NOI_TONG_QUAT',
  departmentDisplayName: 'Nội tổng quát',
  appointmentDate: DateTime.utc(2026, 12, 4),
  timeSlot: '11:00-11:30',
  status: 'COMPLETED',
  statusDisplayName: 'Hoàn thành',
);

class Appointments implements AppointmentService {
  @override
  Future<Appointment> getAppointmentById(String id) async => appointment;
  @override
  Future<List<Appointment>> getAppointmentsByPatientId(String id) async => [
    appointment,
  ];
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class Queue implements QueueService {
  @override
  Future<VisitTicket> getTicket(String id) async =>
      throw const QueueServiceException('missing', statusCode: 404);
  @override
  dynamic noSuchMethod(Invocation invocation) => super.noSuchMethod(invocation);
}

class Consultations implements ConsultationGateway {
  @override
  Future<List<Map<String, dynamic>>> getByAppointment(String id) async => [
    {'id': 'consult-1', 'status': 'COMPLETED'},
  ];
}

class Labs implements LabGateway {
  @override
  Future<List<Map<String, dynamic>>> getByConsultation(String id) async =>
      throw StateError('doctor-only endpoint');
  @override
  Future<List<Map<String, dynamic>>> getByPatient(String id) async => [
    {
      'id': 'lab-1',
      'consultationId': 'consult-1',
      'status': 'RESULT_AVAILABLE',
      'items': [
        {
          'id': 'item-1',
          'serviceName': 'CBC',
          'status': 'COMPLETED',
          'resultValue': '7.2',
        },
      ],
    },
    {
      'id': 'lab-2',
      'consultationId': 'other-consult',
      'status': 'RESULT_AVAILABLE',
      'items': [
        {
          'id': 'item-2',
          'serviceName': 'Other',
          'status': 'COMPLETED',
          'resultValue': '99',
        },
      ],
    },
  ];
}

class Prescriptions implements PrescriptionGateway {
  @override
  Future<List<Map<String, dynamic>>> getByConsultation(String id) async => [];
  @override
  Future<List<Map<String, dynamic>>> getByPatient(String id) async => [];
}

class Notifications implements NotificationGateway {
  @override
  Future<List<Map<String, dynamic>>> inbox({int limit = 50}) async => [];
  @override
  Future<Map<String, dynamic>?> markRead(String id) async => null;
}

class FollowUpAppointments extends Appointments {
  final followUp = Appointment(
    id: 'apt-2',
    patientId: 'patient-1',
    department: 'NOI_TONG_QUAT',
    departmentDisplayName: 'Nội tổng quát',
    appointmentDate: DateTime.utc(2026, 12, 5),
    timeSlot: '11:00-11:30',
    status: 'CONFIRMED',
    statusDisplayName: 'Đã xác nhận',
    sourceConsultationId: 'consult-1',
  );

  @override
  Future<Appointment> getAppointmentById(String id) async =>
      id == followUp.id ? followUp : appointment;

  @override
  Future<List<Appointment>> getAppointmentsByPatientId(String id) async => [
    appointment,
    followUp,
  ];
}

class FollowUpConsultations extends Consultations {
  @override
  Future<List<Map<String, dynamic>>> getByAppointment(String id) async {
    if (id == 'apt-2') return [];
    return super.getByAppointment(id);
  }
}

class SignedPrescriptions extends Prescriptions {
  final requested = <String>[];

  @override
  Future<List<Map<String, dynamic>>> getByConsultation(String id) async {
    requested.add(id);
    return [
      {
        'id': 'rx-1',
        'status': 'CONFIRMED',
        'items': [
          {'medicineName': 'QA'},
        ],
      },
    ];
  }
}

void main() {
  test(
    'a follow-up without a consultation does not inherit the previous visit',
    () async {
      final appointments = FollowUpAppointments();
      final prescriptions = SignedPrescriptions();
      final repository = BackendJourneyRepository(
        appointmentService: appointments,
        queueService: Queue(),
        consultationService: FollowUpConsultations(),
        labService: Labs(),
        prescriptionService: prescriptions,
        notificationService: Notifications(),
      );
      final original = await repository.bootstrap(
        appointment: appointment,
        patientId: 'patient-1',
      );
      expect(original.status, JourneyStatus.completed);
      expect(original.prescription?.id, 'rx-1');
      expect(original.laboratoryOrders, hasLength(1));

      final next = await repository.bootstrap(
        appointment: appointments.followUp,
        patientId: 'patient-1',
      );
      expect(next.status, JourneyStatus.booked);
      expect(next.prescription, isNull);
      expect(next.laboratoryOrders, isEmpty);
      expect(prescriptions.requested, ['consult-1']);
    },
  );

  test(
    'patient journey loads only this consultation from published patient lab orders',
    () async {
      final repository = BackendJourneyRepository(
        appointmentService: Appointments(),
        queueService: Queue(),
        consultationService: Consultations(),
        labService: Labs(),
        prescriptionService: Prescriptions(),
        notificationService: Notifications(),
      );
      final journey = await repository.bootstrap(
        appointment: appointment,
        patientId: 'patient-1',
      );
      expect(journey.laboratoryOrders.map((order) => order.name), ['CBC']);
      expect(journey.laboratoryOrders.single.result, isNotNull);
    },
  );
}
