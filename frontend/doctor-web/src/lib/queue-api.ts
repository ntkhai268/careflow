import { api } from "./api";

export interface QueueEntry {
  entryId: string;
  appointmentId: string | null;
  patientName?: string | null;
  patientId: string;
  userId: string;
  departmentId: string;
  departmentName: string;
  roomCode: string;
  queueDate: string;
  queueNumber: string;
  priorityLevel: "APPOINTMENT" | "PRIORITY" | "EMERGENCY" | "WALK_IN" | "RESULT_REVIEW";
  queueStatus: "WAITING" | "TICKET_ISSUED" | "QUEUED" | "CHECKED_IN" | "CALLED" | "IN_PROGRESS" | "COMPLETED" | "MISSED" | "CANCELLED" | "NO_SHOW";
  effectivePosition: number | null;
  estimatedWaitMinutes: number | null;
  callAttempts: number;
  missedCount: number;
  calledByUserId: string | null;
  scheduledStartAt: string | null;
  timeSlot?: string | null;
  lateCheckIn?: boolean;
  callEligible?: boolean;
  callEligibilityReason?: string | null;
  earlyInvitationStatus?: "NOT_OFFERED" | "PENDING" | "ACCEPTED" | "DECLINED" | "EXPIRED";
  earlyInvitationExpiresAt?: string | null;
  checkedInAt: string | null;
  calledAt: string | null;
  startedAt: string | null;
  completedAt: string | null;
  missedAt: string | null;
  type?: "CONSULTATION" | "LAB_EXECUTION" | "PHARMACY_DISPENSING";
  consultationPhase?: "INITIAL" | "RESULT_REVIEW";
  schedulingLane?: "PRIORITY" | "NORMAL" | "RESULT_REVIEW" | null;
  queueClass?: "NORMAL" | "PRIORITY" | null;
  servicePointId?: string | null;
  consultationId?: string | null;
  labOrderId?: string | null;
  prescriptionId?: string | null;
}

export interface QueueDashboardResponse {
  departmentId: string;
  departmentName: string;
  roomCode: string;
  queueDate: string;
  entries: QueueEntry[];
  priorityQueue: QueueEntry[];
  normalQueue: QueueEntry[];
  resultReviewQueue: QueueEntry[];
  recommendedNext: QueueEntry | null;
  lastServedLane: "PRIORITY" | "NORMAL" | "RESULT_REVIEW" | null;
  schedulerVersion: number;
  missedPolicy: "REQUEUE_FRONT" | "REQUEUE_BACK" | "REQUIRE_MANUAL";
  maxCallAttempts: number;
  receptionActive: boolean;
  recommendationReason: string | null;
  cyclePlan: string;
  cycleReason: string;
  dynamicWeightsEnabled: boolean;
}

export interface EarlyInvitationCandidate {
  entryId: string;
  queueNumber: string;
  patientName: string | null;
  waitMinutes: number;
  reason: string;
}

export type ManualQueueCallReason = "CLINICAL_URGENCY" | "PATIENT_REQUEST" | "OPERATIONAL";

export interface ServicePointQueueResponse {
  servicePointId: string;
  queueDate: string;
  entries: QueueEntry[];
  recommendedNext: QueueEntry | null;
}

export interface VisitTicket {
  ticketId: string;
  status: string;
}

export interface CheckInRequest {
  qrToken?: string;
  ticketCode?: string;
  roomId?: string;
  queueClass?: "INITIAL" | "RESULT_REVIEW" | "PRIORITY";
  priorityReasonCode?: string;
}

export interface HospitalCheckInQr {
  siteId: string;
  sessionCode: string;
  sessionDate: string;
  qrToken: string;
  expiresAt: string;
}

export interface HospitalCheckInConfig {
  id: string;
  siteId: string;
  facilityName: string;
  latitude: number;
  longitude: number;
  radiusMeters: number;
  maxAccuracyMeters: number;
  updatedAt: string | null;
}

export interface HospitalCheckInConfigRequest {
  siteId: string;
  facilityName: string;
  latitude: number;
  longitude: number;
  radiusMeters: number;
  maxAccuracyMeters: number;
}

export const queueApi = {
  completionEntries: (consultationId: string, patientId: string, initialEntryId: string) =>
    api.get<Array<{ entryId: string; phase: string; status: string }>>(
      `/api/queues/consultations/${consultationId}/completion-entries?${new URLSearchParams({ patientId, initialEntryId })}`
    ),
  getRoomReception: (roomId: string) =>
    api.get<QueueDashboardResponse>(`/api/queues/rooms/${roomId}/reception`),

  getRoomActive: (roomId: string) =>
    api.get<QueueDashboardResponse>(`/api/queues/rooms/${roomId}/active`),

  getEarlyInvitationCandidate: (roomId: string) =>
    api.get<EarlyInvitationCandidate | null>(`/api/queues/rooms/${roomId}/early-invitation-candidate`),

  inviteEarly: (roomId: string, entryId: string) =>
    api.post<QueueEntry>(`/api/queues/rooms/${roomId}/entries/${entryId}/early-invitation`, {}),

  callNextInRoom: (roomId: string) =>
    api.post<QueueEntry>(`/api/queues/rooms/${roomId}/call-next`, {}),

  getServicePointActive: (servicePointId: string, date?: string) =>
    api.get<ServicePointQueueResponse>(
      `/api/queues/service-points/${servicePointId}/active${date ? `?date=${date}` : ""}`
    ),

  getTicket: (appointmentId: string) =>
    api.get<VisitTicket>(`/api/queues/tickets/appointment/${appointmentId}`),

  callNextAtServicePoint: (servicePointId: string) =>
    api.post<QueueEntry>(`/api/queues/service-points/${servicePointId}/call-next`, {}),

  checkIn: (data: CheckInRequest) =>
    api.post<QueueEntry>(`/api/queues/check-in`, data),

  callEntry: (entryId: string, overrideReasonCode?: ManualQueueCallReason) =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/call`,
      overrideReasonCode ? { overrideReasonCode } : {}),

  recallEntry: (entryId: string) =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/recall`, {}),

  missEntry: (entryId: string) =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/miss`, {}),

  startEntry: (entryId: string) =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/start`, {}),

  completeEntry: (entryId: string) =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/complete`, {}),

  requeueEntry: (entryId: string, position?: "FRONT" | "BACK") =>
    api.post<QueueEntry>(`/api/queues/entries/${entryId}/requeue`, { position }),

  getHospitalCheckInQr: (session = "MORNING") =>
    api.get<HospitalCheckInQr>(
      `/api/queues/hospital-check-in-qr?session=${encodeURIComponent(session)}`,
    ),

  getHospitalCheckInConfig: () =>
    api.get<HospitalCheckInConfig>("/api/queues/hospital-check-in-config"),

  updateHospitalCheckInConfig: (data: HospitalCheckInConfigRequest) =>
    api.put<HospitalCheckInConfig>("/api/queues/hospital-check-in-config", data),
};
