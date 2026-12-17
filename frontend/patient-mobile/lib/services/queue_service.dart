import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config/api_config.dart';
import '../models/queue.dart';
import '../utils/api_error_message.dart';
import 'api_service.dart';

class QueueServiceException implements Exception {
  const QueueServiceException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class QueueService {
  QueueService(this._api);

  final ApiService _api;

  Future<VisitTicket> getTicket(String appointmentId) async {
    try {
      final response = await _api.get(
        '${ApiConfig.queues}/tickets/appointment/$appointmentId',
      );
      return VisitTicket.fromJson(
        Map<String, dynamic>.from(response.data['data'] as Map),
      );
    } on DioException catch (error) {
      throw _mapError(error, notFound: 'Phiếu khám đang được hệ thống cấp.');
    }
  }

  Future<PatientQueueStatus> getForAppointment(String appointmentId) async {
    try {
      final response = await _api.get(
        '${ApiConfig.queues}/tickets/appointment/$appointmentId/status',
      );
      return PatientQueueStatus.fromJson(
        Map<String, dynamic>.from(response.data['data'] as Map),
      );
    } on DioException catch (error) {
      throw _mapError(error, notFound: 'Phiếu khám đang được hệ thống cấp.');
    }
  }

  Future<PatientQueueStatus> getCurrent(String patientId) async {
    try {
      final response = await _api.get(
        '${ApiConfig.queues}/patients/$patientId/current',
      );
      return PatientQueueStatus.fromJson(
        Map<String, dynamic>.from(response.data['data'] as Map),
      );
    } on DioException catch (error) {
      throw _mapError(error, notFound: 'Bạn chưa ở trong hàng đợi phòng khám.');
    }
  }

  Future<void> setPresence(String entryId, bool present) async {
    try {
      await _api.post(
        '${ApiConfig.queues}/entries/$entryId/presence?present=$present',
        data: const <String, dynamic>{},
      );
    } on DioException catch (error) {
      throw _mapError(
        error,
        notFound: 'Không tìm thấy phiếu khám.',
        fallback: 'Chưa cập nhật được trạng thái có mặt. Vui lòng thử lại.',
      );
    }
  }

  Future<void> respondToEarlyInvitation({
    required String entryId,
    required bool accepted,
  }) async {
    try {
      await _api.post(
        '${ApiConfig.queues}/entries/$entryId/early-invitation/response',
        data: {'accepted': accepted},
      );
    } on DioException catch (error) {
      throw _mapError(
        error,
        notFound: 'Không tìm thấy phiếu khám.',
        fallback: 'Không thể phản hồi lời mời khám sớm. Vui lòng thử lại.',
      );
    }
  }

  Future<void> checkInAtHospital({
    required String appointmentId,
    required String checkInQrToken,
    required double latitude,
    required double longitude,
    required double accuracyMeters,
  }) async {
    try {
      await _api.post(
        '${ApiConfig.queues}/check-in',
        data: {
          'appointmentId': appointmentId,
          'checkInQrToken': checkInQrToken,
          'latitude': latitude,
          'longitude': longitude,
          'accuracyMeters': accuracyMeters,
        },
      );
    } on DioException catch (error) {
      throw _mapError(
        error,
        notFound: 'Không tìm thấy lịch hẹn để check-in.',
        fallback:
            'Không thể check-in. Hãy đảm bảo bạn đang ở trong khuôn viên bệnh viện.',
      );
    }
  }

  QueueServiceException _mapError(
    DioException error, {
    required String notFound,
    String fallback = 'Không thể tải trạng thái hàng đợi. Vui lòng thử lại.',
  }) {
    final status = error.response?.statusCode;
    if (status == 404) {
      return QueueServiceException(notFound, statusCode: status);
    }
    return QueueServiceException(
      ApiErrorMessage.from(error, fallback: fallback),
      statusCode: status,
    );
  }
}

final queueServiceProvider = Provider<QueueService>(
  (ref) => QueueService(ref.watch(apiServiceProvider)),
);

final queueTicketProvider = FutureProvider.autoDispose
    .family<VisitTicket, String>(
      (ref, appointmentId) =>
          ref.watch(queueServiceProvider).getTicket(appointmentId),
    );

final appointmentQueueStatusProvider = FutureProvider.autoDispose
    .family<PatientQueueStatus, String>((ref, appointmentId) async {
      return ref.watch(queueServiceProvider).getForAppointment(appointmentId);
    });
