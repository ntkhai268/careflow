import 'package:careflow_patient/models/appointment.dart';
import 'package:careflow_patient/config/theme.dart';
import 'package:careflow_patient/screens/appointment/appointment_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'appointment_journey_integration_test.dart' as fixtures;

void main() {
  testWidgets(
    'last appointment time stays clear of the booking button at list end',
    (tester) async {
      // Flutter's test Ahem font uses full-width glyphs; keep this vertical
      // overlap test wide enough to avoid a false horizontal text overflow.
      tester.view.physicalSize = const Size(1208, 1920);
      tester.view.devicePixelRatio = 2.625;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);

      final appointments = List.generate(
        5,
        (index) => Appointment(
          id: 'apt-${index + 1}',
          patientId: fixtures.patient.id,
          patientName: fixtures.patient.fullName,
          department: 'NOI_TONG_QUAT',
          departmentDisplayName: 'Nội tổng quát',
          appointmentDate: DateTime(2026, 12, index + 1),
          timeSlot: index == 4 ? '17:00 - 17:30' : '08:00 - 08:30',
          status: 'CONFIRMED',
          statusDisplayName: 'Đã xác nhận',
        ),
      );
      final service = fixtures.FakeAppointmentService(
        appointments: appointments,
      );
      final repository = fixtures.RecordingJourneyRepository();
      final router = fixtures.testRouter(
        Theme(data: AppTheme.lightTheme, child: const AppointmentScreen()),
      );
      addTearDown(router.dispose);

      await tester.pumpWidget(
        fixtures.integrationApp(
          router: router,
          service: service,
          repository: repository,
          patientOverride: fixtures.patient,
        ),
      );
      await tester.pumpAndSettle();

      final list = find.byType(ListView);
      await tester.drag(list, const Offset(0, -2000));
      await tester.pumpAndSettle();

      final finalAppointmentTime = find.text('17:00 - 17:30');
      final bookingButton = find.widgetWithText(
        FloatingActionButton,
        'Đặt lịch',
      );
      expect(
        tester.getRect(list).bottom,
        lessThanOrEqualTo(tester.getRect(bookingButton).top),
        reason: 'the scroll viewport must not extend behind the booking button',
      );
      expect(finalAppointmentTime, findsOneWidget);
      expect(
        tester
            .getRect(finalAppointmentTime)
            .overlaps(tester.getRect(bookingButton)),
        isFalse,
        reason: 'the floating button must not cover the last appointment time',
      );
    },
  );
}
