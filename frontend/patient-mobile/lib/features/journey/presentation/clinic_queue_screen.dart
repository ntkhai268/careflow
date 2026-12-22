import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../config/theme.dart';
import '../../../models/queue.dart';
import '../../../services/queue_service.dart';
import '../application/journey_providers.dart';
import '../data/journey_repository.dart';
import '../domain/journey_models.dart';
import 'widgets/journey_status_card.dart';

class ClinicQueueScreen extends ConsumerStatefulWidget {
  const ClinicQueueScreen({super.key, required this.appointmentId});

  final String appointmentId;

  @override
  ConsumerState<ClinicQueueScreen> createState() => _ClinicQueueScreenState();
}

class _ClinicQueueScreenState extends ConsumerState<ClinicQueueScreen>
    with WidgetsBindingObserver {
  Timer? _refreshTimer;
  DateTime? _lastUpdate;
  String? _lastAppointment;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _refreshTimer = Timer.periodic(const Duration(seconds: 20), (_) {
      if (mounted && ref.read(realQueueEnabledProvider)) {
        ref.invalidate(appointmentQueueStatusProvider(widget.appointmentId));
      }
    });
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed &&
        ref.read(realQueueEnabledProvider)) {
      ref.invalidate(appointmentQueueStatusProvider(widget.appointmentId));
    }
  }

  @override
  Widget build(BuildContext context) {
    if (ref.watch(realQueueEnabledProvider)) {
      final queue = ref.watch(
        appointmentQueueStatusProvider(widget.appointmentId),
      );
      return Scaffold(
        appBar: AppBar(
          title: const Text('Hàng đợi phòng khám'),
          actions: [
            IconButton(
              tooltip: 'Cập nhật',
              onPressed: () => ref.invalidate(
                appointmentQueueStatusProvider(widget.appointmentId),
              ),
              icon: const Icon(Icons.refresh_rounded),
            ),
          ],
        ),
        body: queue.when(
          loading: () => const Center(child: CircularProgressIndicator()),
          error: (error, _) => _QueueMessage(
            _lastUpdate != null &&
                    _lastAppointment == widget.appointmentId &&
                    error is QueueServiceException &&
                    error.statusCode == null
                ? 'Mất kết nối. Cập nhật gần nhất lúc ${_clock(_lastUpdate!)}. Ứng dụng sẽ tự thử lại.'
                : error is QueueServiceException
                ? error.message
                : 'Không thể tải trạng thái hàng đợi.',
          ),
          data: (value) {
            _lastUpdate = value.updatedAt;
            _lastAppointment = widget.appointmentId;
            final messenger = ScaffoldMessenger.of(context);
            return _RealQueueBody(
              queue: value,
              onPresence: () async {
                try {
                  await ref
                      .read(queueServiceProvider)
                      .setPresence(value.entryId, value.temporarilyAway);
                } on QueueServiceException catch (error) {
                  if (mounted) {
                    messenger.showSnackBar(
                      SnackBar(content: Text(error.message)),
                    );
                  }
                } finally {
                  if (mounted) {
                    ref.invalidate(
                      appointmentQueueStatusProvider(widget.appointmentId),
                    );
                  }
                }
              },
              onRefresh: () async {
                ref.invalidate(
                  appointmentQueueStatusProvider(widget.appointmentId),
                );
                await ref.read(
                  appointmentQueueStatusProvider(widget.appointmentId).future,
                );
              },
              onEarlyInvitationResponse: (accepted) async {
                try {
                  await ref
                      .read(queueServiceProvider)
                      .respondToEarlyInvitation(
                        entryId: value.entryId,
                        accepted: accepted,
                      );
                  if (mounted) {
                    ref.invalidate(
                      appointmentQueueStatusProvider(widget.appointmentId),
                    );
                  }
                } on QueueServiceException catch (error) {
                  if (mounted) {
                    messenger.showSnackBar(
                      SnackBar(content: Text(error.message)),
                    );
                  }
                }
              },
            );
          },
        ),
      );
    }
    final journey = ref.watch(
      journeyForAppointmentProvider(widget.appointmentId),
    );
    return Scaffold(
      appBar: AppBar(title: const Text('Hàng đợi phòng khám')),
      body: journey.when(
        loading: () => const _QueueMessage('Đang tải trạng thái hàng đợi...'),
        error: (error, _) => _QueueMessage(
          error is JourneyBackendUnavailable
              ? 'Hành trình khám đang chờ backend triển khai.'
              : 'Không thể tải trạng thái hàng đợi.',
        ),
        data: (value) => _QueueBody(journey: value),
      ),
    );
  }
}

String _clock(DateTime value) =>
    '${value.hour.toString().padLeft(2, '0')}:${value.minute.toString().padLeft(2, '0')}';

class _RealQueueBody extends StatelessWidget {
  const _RealQueueBody({
    required this.queue,
    required this.onRefresh,
    required this.onEarlyInvitationResponse,
    required this.onPresence,
  });

  final PatientQueueStatus queue;
  final Future<void> Function() onRefresh;
  final Future<void> Function(bool accepted) onEarlyInvitationResponse;
  final Future<void> Function() onPresence;

  @override
  Widget build(BuildContext context) {
    final called = queue.status == 'CALLED';
    final inProgress = queue.status == 'IN_PROGRESS';
    final completed = queue.status == 'COMPLETED';
    final position = queue.position;
    final headline = switch (queue.status) {
      'CALLED' => 'Đã đến lượt bạn',
      'IN_PROGRESS' => 'Bác sĩ đang khám cho bạn',
      'COMPLETED' => 'Lượt khám đã hoàn tất',
      'MISSED' => 'Bạn đã lỡ lượt gọi',
      'NO_SHOW' => 'Lịch khám đã ghi nhận vắng mặt',
      'WAITING' || 'TICKET_ISSUED' => 'Bạn chưa check-in',
      'CANCELLED' => 'Lượt khám đã hủy',
      _ when queue.temporarilyAway => 'Bạn đang tạm vắng',
      _ when position != null && position > 1 =>
        'Còn ${position - 1} người phía trước',
      _ => 'Bạn đang ở đầu hàng đợi',
    };
    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.all(AppSpacing.base),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(AppSpacing.xl),
              child: Column(
                children: [
                  Icon(
                    called
                        ? Icons.campaign_rounded
                        : inProgress || completed
                        ? Icons.medical_services_rounded
                        : Icons.people_alt_rounded,
                    color: called ? AppColors.success : AppColors.primary,
                    size: 52,
                  ),
                  const SizedBox(height: AppSpacing.md),
                  Text(
                    headline,
                    style: Theme.of(context).textTheme.headlineSmall,
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: AppSpacing.lg),
                  Text('Số thứ tự ${queue.queueNumber}'),
                  const SizedBox(height: AppSpacing.xs),
                  Text(
                    queue.roomCode,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  if (queue.status != 'CANCELLED' &&
                      queue.status != 'NO_SHOW' &&
                      queue.status != 'WAITING' &&
                      queue.status != 'TICKET_ISSUED' &&
                      (queue.estimateDelayed ||
                          queue.estimatedWaitMinutes != null)) ...[
                    const SizedBox(height: AppSpacing.xs),
                    if (queue.estimateDelayed)
                      const Text(
                        'Phòng khám đang chậm hơn dự kiến. Thời gian chờ có thể thay đổi; vui lòng chờ thông báo gọi số.',
                        textAlign: TextAlign.center,
                      )
                    else
                      Text(
                        'Dự kiến chờ khoảng ${queue.estimatedWaitMinutes} phút',
                      ),
                  ],
                ],
              ),
            ),
          ),
          if (queue.canChangePresence)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(
                  children: [
                    Text(
                      queue.temporarilyAway
                          ? 'Bạn sẽ không nhận lời mời khám sớm. Hãy quay lại trước khung giờ đã phân.'
                          : 'Nếu bạn rời phòng chờ, hãy báo tạm vắng để ngừng nhận lời mời khám sớm.',
                    ),
                    OutlinedButton(
                      onPressed: onPresence,
                      child: Text(
                        queue.temporarilyAway ? 'Đã quay lại' : 'Báo tạm vắng',
                      ),
                    ),
                  ],
                ),
              ),
            ),
          if (queue.lateCheckIn)
            Card(
              color: AppColors.warningLight,
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Text(
                  'Bạn đã đến sau khung giờ${queue.timeSlot == null ? '' : ' ${queue.timeSlot}'}. Hệ thống vẫn ghi nhận check-in; lượt được xếp theo thời điểm bạn đến. Quyền ưu tiên đã xác minh vẫn được giữ.',
                  style: const TextStyle(color: AppColors.textPrimary),
                ),
              ),
            ),
          if (queue.earlyInvitationStatus == 'PENDING') ...[
            const SizedBox(height: AppSpacing.md),
            Card(
              color: Theme.of(context).colorScheme.primaryContainer,
              child: Padding(
                padding: const EdgeInsets.all(AppSpacing.md),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Phòng khám đang trống',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    const SizedBox(height: AppSpacing.xs),
                    const Text(
                      'Phòng khám gửi lời mời khám sớm. Bạn có thể phản hồi trong 2 phút; đây chưa phải lệnh gọi vào khám.',
                    ),
                    const SizedBox(height: AppSpacing.md),
                    Wrap(
                      spacing: AppSpacing.sm,
                      runSpacing: AppSpacing.sm,
                      children: [
                        FilledButton(
                          onPressed: () => onEarlyInvitationResponse(true),
                          child: const Text('Đồng ý khám sớm'),
                        ),
                        OutlinedButton(
                          onPressed: () => onEarlyInvitationResponse(false),
                          child: const Text('Từ chối'),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
          ] else if (queue.earlyInvitationStatus == 'ACCEPTED') ...[
            const SizedBox(height: AppSpacing.md),
            const Card(
              child: Padding(
                padding: EdgeInsets.all(AppSpacing.md),
                child: Text(
                  'Bạn đã đồng ý khám sớm. Hãy theo dõi lệnh gọi của phòng; lời mời chưa phải là lượt gọi.',
                ),
              ),
            ),
          ] else if (queue.earlyInvitationStatus == 'DECLINED' ||
              queue.earlyInvitationStatus == 'EXPIRED') ...[
            const SizedBox(height: AppSpacing.md),
            const Card(
              child: Padding(
                padding: EdgeInsets.all(AppSpacing.md),
                child: Text(
                  'Lời mời khám sớm đã kết thúc. Phiếu và vị trí hàng đợi của bạn vẫn được giữ.',
                ),
              ),
            ),
          ],
          const SizedBox(height: AppSpacing.md),
          if (queue.updatedAt != null)
            Text(
              'Cập nhật lúc ${_clock(queue.updatedAt!)}',
              textAlign: TextAlign.center,
            ),
          const Text(
            'Hàng đợi tự cập nhật khoảng mỗi 20 giây. Bạn cũng có thể kéo xuống để cập nhật ngay.',
            textAlign: TextAlign.center,
          ),
        ],
      ),
    );
  }
}

class _QueueBody extends StatelessWidget {
  const _QueueBody({required this.journey});

  final PatientJourney? journey;

  @override
  Widget build(BuildContext context) {
    final queue = journey?.clinicQueue;
    if (journey == null || queue == null) {
      return const _QueueMessage('Bạn chưa ở trong hàng đợi phòng khám.');
    }
    final called = journey!.status == JourneyStatus.called;
    final consulting = journey!.status == JourneyStatus.inConsultation;
    return ListView(
      padding: const EdgeInsets.all(AppSpacing.base),
      children: [
        JourneyStatusCard(journey: journey!),
        const SizedBox(height: AppSpacing.base),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(AppSpacing.xl),
            child: Column(
              children: [
                Icon(
                  called ? Icons.campaign_rounded : Icons.people_alt_rounded,
                  color: called ? AppColors.success : AppColors.primary,
                  size: 48,
                ),
                const SizedBox(height: AppSpacing.md),
                Text(
                  called
                      ? 'Đã đến lượt bạn'
                      : consulting
                      ? 'Bác sĩ đang khám cho bạn'
                      : 'Còn ${queue.peopleAhead} người phía trước',
                  style: Theme.of(context).textTheme.headlineSmall,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: AppSpacing.md),
                const Text('Phòng khám'),
                Text(
                  queue.room,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                const SizedBox(height: AppSpacing.xs),
                const Text('Thời gian chờ'),
                Text(queue.expectedWait),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

class _QueueMessage extends StatelessWidget {
  const _QueueMessage(this.message);

  final String message;

  @override
  Widget build(BuildContext context) => Center(
    child: Padding(
      padding: const EdgeInsets.all(AppSpacing.xxl),
      child: Text(message, textAlign: TextAlign.center),
    ),
  );
}
