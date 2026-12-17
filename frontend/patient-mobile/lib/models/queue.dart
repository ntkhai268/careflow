class VisitTicket {
  const VisitTicket({
    required this.ticketId,
    required this.ticketCode,
    required this.appointmentId,
    required this.patientId,
    required this.queueNumber,
    required this.department,
    required this.departmentDisplayName,
    required this.roomId,
    required this.roomDisplayName,
    required this.appointmentDate,
    required this.timeSlot,
    this.qrToken,
    required this.status,
  });

  final String ticketId;
  final String ticketCode;
  final String appointmentId;
  final String patientId;
  final String queueNumber;
  final String department;
  final String departmentDisplayName;
  final String roomId;
  final String roomDisplayName;
  final DateTime appointmentDate;
  final String timeSlot;
  final String? qrToken;
  final String status;

  factory VisitTicket.fromJson(Map<String, dynamic> json) => VisitTicket(
    ticketId: json['ticketId'] as String,
    ticketCode: json['ticketCode'] as String,
    appointmentId: json['appointmentId'] as String,
    patientId: json['patientId'] as String,
    queueNumber: json['queueNumber'].toString(),
    department: json['department'] as String,
    departmentDisplayName: json['departmentDisplayName'] as String,
    roomId: json['roomId'] as String,
    roomDisplayName: json['roomDisplayName'] as String,
    appointmentDate: DateTime.parse(json['appointmentDate'] as String),
    timeSlot: (json['timeSlot'] as String?) ?? '',
    qrToken: json['qrToken'] as String?,
    status: json['status'] as String,
  );
}

class PatientQueueStatus {
  const PatientQueueStatus({
    required this.entryId,
    required this.patientId,
    required this.roomCode,
    required this.queueNumber,
    required this.status,
    required this.position,
    required this.estimatedWaitMinutes,
    this.earlyInvitationStatus = 'NOT_OFFERED',
    this.earlyInvitationExpiresAt,
    this.lateCheckIn = false,
    this.canChangePresence = false,
    this.temporarilyAway = false,
    this.estimateDelayed = false,
    this.updatedAt,
    this.timeSlot,
    this.checkedInAt,
    this.calledAt,
    this.startedAt,
    this.type,
    this.consultationPhase,
    this.servicePointId,
  });

  final String entryId;
  final String patientId;
  final String roomCode;
  final String queueNumber;
  final String status;
  final int? position;
  final int? estimatedWaitMinutes;
  final String earlyInvitationStatus;
  final DateTime? earlyInvitationExpiresAt;
  final bool lateCheckIn;
  final bool canChangePresence;
  final bool temporarilyAway;
  final bool estimateDelayed;
  final DateTime? updatedAt;
  final String? timeSlot;
  final DateTime? checkedInAt;
  final DateTime? calledAt;
  final DateTime? startedAt;
  final String? type;
  final String? consultationPhase;
  final String? servicePointId;

  factory PatientQueueStatus.fromJson(Map<String, dynamic> json) =>
      PatientQueueStatus(
        entryId: json['entryId'] as String,
        patientId: json['patientId'] as String,
        roomCode: (json['roomCode'] ?? json['servicePointId'] ?? '').toString(),
        queueNumber: json['queueNumber'].toString(),
        status: (json['queueStatus'] ?? json['status']) as String,
        position: json['effectivePosition'] as int?,
        estimatedWaitMinutes: json['estimatedWaitMinutes'] as int?,
        earlyInvitationStatus:
            (json['earlyInvitationStatus'] as String?) ?? 'NOT_OFFERED',
        earlyInvitationExpiresAt: _optionalDateTime(
          json['earlyInvitationExpiresAt'],
        ),
        lateCheckIn: (json['lateCheckIn'] as bool?) ?? false,
        canChangePresence: json['canChangePresence'] == true,
        temporarilyAway: json['temporarilyAway'] == true,
        estimateDelayed: json['estimateDelayed'] == true,
        updatedAt: DateTime.now(),
        timeSlot: json['timeSlot'] as String?,
        checkedInAt: _optionalDateTime(json['checkedInAt']),
        calledAt: _optionalDateTime(json['calledAt']),
        startedAt: _optionalDateTime(json['startedAt']),
        type: json['type'] as String?,
        consultationPhase: json['consultationPhase'] as String?,
        servicePointId: json['servicePointId'] as String?,
      );
}

DateTime? _optionalDateTime(Object? value) {
  if (value == null) return null;
  return DateTime.tryParse(value.toString());
}
