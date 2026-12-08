import 'package:careflow_patient/models/queue.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('ticket without a scheduled slot remains readable', () {
    final ticket = VisitTicket.fromJson({
      'ticketId': 'ticket-1',
      'ticketCode': 'NOI-001',
      'appointmentId': 'appointment-1',
      'patientId': 'patient-1',
      'queueNumber': 'NOI-001',
      'department': 'NOI_TONG_QUAT',
      'departmentDisplayName': 'Nội tổng quát',
      'roomId': 'ROOM-01',
      'roomDisplayName': 'Phòng 01',
      'appointmentDate': '2026-12-04',
      'timeSlot': null,
      'status': 'CANCELLED',
    });
    expect(ticket.timeSlot, isEmpty);
    expect(ticket.appointmentId, 'appointment-1');
  });
}
