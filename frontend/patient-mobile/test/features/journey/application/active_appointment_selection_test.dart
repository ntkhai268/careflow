import 'package:careflow_patient/features/journey/application/journey_providers.dart';
import 'package:careflow_patient/models/appointment.dart';
import 'package:flutter_test/flutter_test.dart';

Appointment visit(
  DateTime date,
  String status, {
  String patient = 'patient-1',
}) => Appointment(
  id: 'apt',
  patientId: patient,
  department: 'NOI',
  departmentDisplayName: 'Nội',
  appointmentDate: date,
  timeSlot: '11:00-11:30',
  status: status,
  statusDisplayName: status,
);

void main() {
  final now = DateTime(2026, 12, 4, 11, 0);
  test(
    'only restores current or upcoming active appointments for this patient',
    () {
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 10, 25), 'CHECKED_IN'),
          'patient-1',
          now,
        ),
        isFalse,
      );
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 12, 3), 'CONFIRMED'),
          'patient-1',
          now,
        ),
        isFalse,
      );
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 12, 4), 'CHECKED_IN'),
          'patient-1',
          now,
        ),
        isTrue,
      );
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 12, 5), 'CONFIRMED'),
          'patient-1',
          now,
        ),
        isTrue,
      );
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 12, 4), 'COMPLETED'),
          'patient-1',
          now,
        ),
        isFalse,
      );
      expect(
        shouldRestoreJourney(
          visit(DateTime(2026, 12, 4), 'CONFIRMED', patient: 'other'),
          'patient-1',
          now,
        ),
        isFalse,
      );
    },
  );
}
