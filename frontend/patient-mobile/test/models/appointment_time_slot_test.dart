import 'package:flutter_test/flutter_test.dart';
import 'package:careflow_patient/models/appointment.dart';

void main() {
  test('uses the online quota when showing remaining booking slots', () {
    final slot = AppointmentTimeSlot.fromJson({
      'timeSlot': '08:00-08:30',
      'bookedCount': 3,
      'capacity': 5,
      'remaining': 2,
      'onlineCapacity': 3,
      'onlineBookedCount': 2,
      'onlineRemaining': 1,
      'available': true,
    });

    expect(slot.remaining, 1);
  });

  test('keeps compatibility with availability responses without online quota', () {
    final slot = AppointmentTimeSlot.fromJson({
      'timeSlot': '08:00-08:30',
      'bookedCount': 1,
      'capacity': 5,
      'remaining': 4,
      'available': true,
    });

    expect(slot.remaining, 4);
  });
}
