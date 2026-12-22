import 'package:careflow_patient/screens/notification/notification_resource_screen.dart';
import 'package:careflow_patient/services/notification_resource_service.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets(
    'prescription notification displays patient, status and medicine details',
    (tester) async {
      const resource = NotificationResource(
        {'title': 'Đã có toa thuốc'},
        'prescription',
        {
          'status': 'CONFIRMED',
          'externalPurchase': true,
          'items': [
            {
              'medicineName': 'Amlodipine 5mg',
              'dosage': '1 viên / lần',
              'frequency': '2 lần / ngày',
              'timing': 'Sau khi ăn',
              'quantity': 10,
              'unit': 'viên',
              'duration': 5,
            },
          ],
          'notes': 'Dùng theo chỉ dẫn',
        },
        {'fullName': 'Bệnh nhân thử nghiệm'},
      );
      await tester.pumpWidget(
        ProviderScope(
          overrides: [
            notificationResourceProvider(
              'test',
            ).overrideWith((ref) async => resource),
          ],
          child: const MaterialApp(
            home: NotificationResourceScreen(notificationId: 'test'),
          ),
        ),
      );
      await tester.pumpAndSettle();
      for (final value in [
        'Bệnh nhân thử nghiệm',
        'Đã xác nhận',
        'Mua thuốc bên ngoài',
        'Amlodipine 5mg',
        '1 viên / lần',
        '2 lần / ngày',
        'Sau khi ăn',
        '10 viên',
        '5',
      ]) {
        expect(find.text(value), findsOneWidget);
      }
      await tester.scrollUntilVisible(find.text('Dùng theo chỉ dẫn'), 200);
      expect(find.text('Dùng theo chỉ dẫn'), findsOneWidget);
    },
  );
}
