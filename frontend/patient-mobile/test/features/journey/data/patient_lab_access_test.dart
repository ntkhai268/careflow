import 'package:careflow_patient/features/journey/data/backend_journey_repository.dart';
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

void main() {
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
