import 'package:careflow_patient/models/appointment.dart';
import 'package:careflow_patient/screens/appointment/appointment_detail_screen.dart';
import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'appointment_journey_integration_test.dart' as fixtures;

class FailingDetailService extends fixtures.FakeAppointmentService {
  FailingDetailService(this.status);
  final int status;
  @override
  Future<Appointment> getAppointmentById(String id) async {
    final request = RequestOptions(path: '/appointments/$id');
    throw DioException(
      requestOptions: request,
      response: Response(requestOptions: request, statusCode: status),
      type: DioExceptionType.badResponse,
    );
  }
}

void main() {
  setUpAll(() => initializeDateFormatting('vi'));
  for (final scenario in [
    (503, 'Không thể tải thông tin lịch khám. Vui lòng thử lại.'),
    (404, 'Không tìm thấy dữ liệu yêu cầu.'),
    (403, 'Bạn không có quyền thực hiện thao tác này.'),
  ]) {
    testWidgets('hiển thị lỗi HTTP ${scenario.$1}', (tester) async {
      final router = fixtures.testRouter(
        const AppointmentDetailScreen(appointmentId: 'apt-1'),
      );
      addTearDown(router.dispose);
      await tester.pumpWidget(
        fixtures.integrationApp(
          router: router,
          service: FailingDetailService(scenario.$1),
          repository: fixtures.RecordingJourneyRepository(),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text(scenario.$2), findsOneWidget);
      expect(find.text('Thử lại'), findsOneWidget);
    });
  }
}
