import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../features/journey/presentation/clinic_queue_screen.dart';
import '../../features/journey/presentation/result_review_screen.dart';
import '../../features/journey/presentation/visit_ticket_screen.dart';
import '../appointment/appointment_detail_screen.dart';
import '../../services/notification_resource_service.dart';
import '../../services/push_notification_service.dart';
import '../../services/notification_channel.dart';
import '../../utils/api_error_message.dart';

class NotificationResourceScreen extends ConsumerWidget {
  const NotificationResourceScreen({super.key, required this.notificationId});
  final String notificationId;
  static const labels = {
    'WAITING': 'Chờ tiếp nhận đúng ngày khám',
    'CHECKED_IN': 'Đã tiếp nhận, đang chờ gọi',
    'QUEUED': 'Đang chờ phục vụ',
    'CALLED': 'Đã được gọi',
    'IN_PROGRESS': 'Đang phục vụ',
    'MISSED': 'Đã lỡ lượt',
    'COMPLETED': 'Đã hoàn tất',
    'CANCELLED': 'Đã hủy',
    'CONFIRMED': 'Đã xác nhận',
    'DISPENSED': 'Đã cấp thuốc',
    'DRAFT': 'Bản nháp',
    'REVIEWED': 'Bác sĩ đã đọc kết quả',
    'RESULT_AVAILABLE': 'Đã có kết quả',
    'AWAITING_CLS': 'Chờ cận lâm sàng',
    'AWAITING_REVIEW': 'Chờ bác sĩ đọc kết quả',
  };
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final result = ref.watch(notificationResourceProvider(notificationId));
    if (result.asError?.error is QueueEntryUnavailable) {
      return Scaffold(
        appBar: AppBar(title: const Text('Thông báo')),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.history, size: 40),
                const SizedBox(height: 12),
                const Text(
                  'Lượt khám này không còn trong hàng đợi.',
                  textAlign: TextAlign.center,
                ),
                TextButton(
                  onPressed: () => Navigator.canPop(context)
                      ? Navigator.pop(context)
                      : context.go('/'),
                  child: const Text('Quay lại'),
                ),
              ],
            ),
          ),
        ),
      );
    }
    final resource = result.asData?.value;
    final appointmentId = resource?.data['appointmentId'];
    final action = resource?.notification['action'];
    final type = action is Map ? action['type'] : null;
    if (resource?.kind == 'appointment') {
      return AppointmentDetailScreen(
        appointmentId: resource!.data['id'] as String,
      );
    }
    if (appointmentId is String &&
        NotificationResourceService.uuid.hasMatch(appointmentId)) {
      switch (type) {
        case 'OPEN_QUEUE':
          return ClinicQueueScreen(appointmentId: appointmentId);
        case 'OPEN_TICKET':
          return VisitTicketScreen(appointmentId: appointmentId);
        case 'OPEN_RESULT_REVIEW':
          return ResultReviewScreen(appointmentId: appointmentId);
      }
    }
    final title = switch (resource?.kind) {
      'prescription' => 'Toa thuốc',
      'lab' =>
        type == 'OPEN_LAB_RESULT'
            ? 'Kết quả xét nghiệm'
            : 'Chỉ định xét nghiệm',
      'consultation' => 'Phiên khám',
      'queue' => type == 'OPEN_TICKET' ? 'Phiếu khám' : 'Hàng đợi',
      _ => 'Thông báo',
    };
    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        actions: [
          IconButton(
            tooltip: 'Tải lại',
            onPressed: () =>
                ref.invalidate(notificationResourceProvider(notificationId)),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: ref
          .watch(notificationResourceProvider(notificationId))
          .when(
            loading: () => const Center(child: CircularProgressIndicator()),
            error: (error, stack) => Center(
              child: Padding(
                padding: const EdgeInsets.all(24),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      ApiErrorMessage.from(
                        error,
                        fallback:
                            'Không mở được tài nguyên. Quyền truy cập hoặc trạng thái có thể đã thay đổi.',
                      ),
                    ),
                    TextButton(
                      onPressed: () => ref.invalidate(
                        notificationResourceProvider(notificationId),
                      ),
                      child: const Text('Thử lại'),
                    ),
                  ],
                ),
              ),
            ),
            data: (resource) {
              if (resource == null) {
                return const Center(
                  child: Text('Đăng nhập để xem thông báo của bạn.'),
                );
              }
              final data = resource.data;
              final status = data['status']?.toString();
              return RefreshIndicator(
                onRefresh: () async {
                  final _ = await ref.refresh(
                    notificationResourceProvider(notificationId).future,
                  );
                },
                child: ListView(
                  padding: const EdgeInsets.all(20),
                  physics: const AlwaysScrollableScrollPhysics(),
                  children: [
                    if (resource.kind == 'queue') ...[
                      Card(
                        margin: EdgeInsets.zero,
                        child: Padding(
                          padding: const EdgeInsets.all(20),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  CircleAvatar(
                                    backgroundColor: Theme.of(
                                      context,
                                    ).colorScheme.primaryContainer,
                                    child: Icon(
                                      Icons.notifications_active_outlined,
                                      color: Theme.of(
                                        context,
                                      ).colorScheme.primary,
                                    ),
                                  ),
                                  const SizedBox(width: 12),
                                  Expanded(
                                    child: Text(
                                      resource.notification['title']
                                              ?.toString() ??
                                          'Thông báo',
                                      style: Theme.of(
                                        context,
                                      ).textTheme.titleLarge,
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 20),
                              Text(
                                'Bệnh nhân',
                                style: Theme.of(context).textTheme.labelLarge,
                              ),
                              const SizedBox(height: 4),
                              Text(
                                resource.patient['fullName']?.toString() ?? '',
                                style: Theme.of(context).textTheme.bodyLarge,
                              ),
                              if (status != null) ...[
                                const SizedBox(height: 16),
                                Text(
                                  'Trạng thái',
                                  style: Theme.of(context).textTheme.labelLarge,
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  labels[status] ?? status,
                                  style: Theme.of(context).textTheme.bodyLarge,
                                ),
                              ],
                              const SizedBox(height: 20),
                              Container(
                                width: double.infinity,
                                padding: const EdgeInsets.all(16),
                                decoration: BoxDecoration(
                                  color: Theme.of(context)
                                      .colorScheme
                                      .primaryContainer
                                      .withValues(alpha: 0.45),
                                  borderRadius: BorderRadius.circular(12),
                                ),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Số thứ tự',
                                      style: Theme.of(
                                        context,
                                      ).textTheme.labelLarge,
                                    ),
                                    const SizedBox(height: 4),
                                    Text(
                                      data['queueNumber']?.toString() ?? '—',
                                      style: Theme.of(context)
                                          .textTheme
                                          .headlineMedium
                                          ?.copyWith(
                                            fontWeight: FontWeight.bold,
                                          ),
                                    ),
                                    const SizedBox(height: 12),
                                    Text(
                                      'Phòng/điểm phục vụ',
                                      style: Theme.of(
                                        context,
                                      ).textTheme.labelLarge,
                                    ),
                                    const SizedBox(height: 4),
                                    Text(
                                      data['roomId']?.toString() ?? '—',
                                      style: Theme.of(
                                        context,
                                      ).textTheme.bodyLarge,
                                    ),
                                    if (data['phase'] == 'RESULT_REVIEW') ...[
                                      const SizedBox(height: 12),
                                      const Text('Lượt quay lại đọc kết quả'),
                                    ],
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ] else ...[
                      Text(
                        resource.notification['title']?.toString() ??
                            'Thông báo',
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                      const SizedBox(height: 12),
                      Text(resource.patient['fullName']?.toString() ?? ''),
                      if (status != null) Text(labels[status] ?? status),
                      const Divider(),
                      if (resource.kind == 'appointment') ...[
                        Text('Ngày khám: ${data['appointmentDate'] ?? ''}'),
                        Text('Ca khám: ${data['timeSlot'] ?? ''}'),
                        Text(
                          'Phòng: ${data['roomDisplayName'] ?? data['roomId'] ?? ''}',
                        ),
                        Text(
                          'Bác sĩ: ${data['doctorName'] ?? 'Chưa ghi nhận'}',
                        ),
                      ],
                      if (resource.kind == 'consultation') ...[
                        Text(
                          'Bác sĩ: ${data['doctorName'] ?? 'Chưa ghi nhận'}',
                        ),
                        if (data['diagnosis'] != null)
                          Text('Chẩn đoán: ${data['diagnosis']}'),
                        if (data['clinicalNotes'] != null)
                          Text(data['clinicalNotes'].toString()),
                      ],
                      if (resource.kind == 'lab')
                        for (final item in data['items'] as List? ?? const [])
                          if (item is Map) ...[
                            Text(
                              item['serviceName']?.toString() ?? '',
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            Text(
                              'Kết quả: ${item['resultValue'] ?? 'Chưa phát hành'} ${item['unit'] ?? ''}',
                            ),
                            if (item['referenceRange'] != null)
                              Text(
                                'Khoảng tham chiếu: ${item['referenceRange']}',
                              ),
                            const SizedBox(height: 12),
                          ],
                      if (resource.kind == 'prescription') ...[
                        if (data['externalPurchase'] == true)
                          const Text('Mua thuốc bên ngoài'),
                        for (final item in data['items'] as List? ?? const [])
                          if (item is Map) ...[
                            Text(
                              item['medicineName']?.toString() ?? '',
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            for (final field in const {
                              'dosage': 'Liều dùng',
                              'frequency': 'Tần suất',
                              'timing': 'Thời điểm',
                            }.entries)
                              if ((item[field.key]?.toString().trim() ?? '')
                                  .isNotEmpty)
                                Text('${field.value}: ${item[field.key]}'),
                            if (item['quantity'] != null)
                              Text(
                                'Số lượng: ${item['quantity']} ${item['unit'] ?? ''}',
                              ),
                            if (item['duration'] != null)
                              Text('Số ngày: ${item['duration']}'),
                            const SizedBox(height: 12),
                          ],
                        if (data['notes'] != null)
                          Text(data['notes'].toString()),
                      ],
                    ],
                  ],
                ),
              );
            },
          ),
    );
  }
}

class NotificationConnectionTile extends ConsumerWidget {
  const NotificationConnectionTile({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final push = ref.watch(pushNotificationServiceProvider),
        channel = ref.watch(notificationChannelProvider);
    return StreamBuilder<NotificationConnection>(
      stream: channel.states,
      initialData: channel.state,
      builder: (context, state) => ValueListenableBuilder<PushStatus>(
        valueListenable: push.statusListenable,
        builder: (_, status, _) {
          final retrying = state.data == NotificationConnection.retrying;
          if (status == PushStatus.registered && !retrying) {
            return const SizedBox.shrink();
          }
          return ListTile(
            dense: true,
            leading: Icon(
              state.data == NotificationConnection.online
                  ? Icons.cloud_done_outlined
                  : Icons.sync,
            ),
            title: Text(
              retrying
                  ? 'Đang kết nối lại; dữ liệu sẽ được tải bù'
                  : status.label,
            ),
            subtitle: retrying && status != PushStatus.registered
                ? Text(status.label)
                : null,
            trailing: switch (status) {
              PushStatus.registered => null,
              PushStatus.registering => const SizedBox.square(
                dimension: 20,
                child: CircularProgressIndicator(strokeWidth: 2),
              ),
              PushStatus.unavailable ||
              PushStatus.signedOut => const SizedBox.shrink(),
              _ => TextButton(
                onPressed: push.enable,
                child: Text(
                  status == PushStatus.failed || status == PushStatus.noToken
                      ? 'Thử lại'
                      : 'Bật push',
                ),
              ),
            },
          );
        },
      ),
    );
  }
}
