import 'package:careflow_patient/features/journey/application/journey_providers.dart';
import 'package:careflow_patient/features/journey/presentation/clinic_queue_screen.dart';
import 'package:careflow_patient/models/queue.dart';
import 'package:careflow_patient/services/queue_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('presence and offline refresh follow the current ticket', (
    tester,
  ) async {
    var fetches = 0;
    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          realQueueEnabledProvider.overrideWithValue(true),
          appointmentQueueStatusProvider('visit').overrideWith((ref) async {
            fetches++;
            if (fetches == 2) throw const QueueServiceException('offline');
            return PatientQueueStatus.fromJson({
              'entryId': 'entry',
              'patientId': 'patient',
              'queueNumber': 'NOI-001',
              'queueStatus': 'CHECKED_IN',
              'canChangePresence': true,
              'temporarilyAway': fetches == 1,
            });
          }),
        ],
        child: const MaterialApp(
          home: ClinicQueueScreen(appointmentId: 'visit'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Đã quay lại'), findsOneWidget);
    await tester.pump(const Duration(seconds: 20));
    await tester.pumpAndSettle();
    expect(find.textContaining('Cập nhật gần nhất'), findsOneWidget);
    await tester.pump(const Duration(seconds: 20));
    await tester.pumpAndSettle();
    expect(find.text('Báo tạm vắng'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
