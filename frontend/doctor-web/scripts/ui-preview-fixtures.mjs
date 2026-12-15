const now = new Date();
const timestamp = now.toISOString();
const date = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).format(now);
const department = { id: "preview-department", code: "NOI_TONG_QUAT", name: "Nội tổng quát", isActive: true };
const room = { id: "ROOM-01", departmentCode: department.code, displayName: "Phòng khám 01", roomType: "CONSULTATION", isActive: true };
const doctor = { id: "preview-doctor", userId: "preview-user", fullName: "Bác sĩ mô phỏng", departmentCode: department.code, departmentName: department.name, assignedRoomId: room.id, isActive: true };
const patient = { id: "preview-patient", fullName: "Bệnh nhân mẫu", dateOfBirth: "1988-05-15", gender: "MALE", allergies: [], medicalHistory: "Dữ liệu mô phỏng" };
const consultation = { id: "preview-consultation", patientId: patient.id, patientName: patient.fullName, doctorId: doctor.id, doctorName: doctor.fullName, status: "IN_PROGRESS", symptoms: "Ho và đau họng", temperature: 37.2, heartRate: 76, bloodPressure: "115/75", spo2: 98, startedAt: timestamp, createdAt: timestamp, updatedAt: timestamp };
const completedConsultations = ["Trịnh Gia Minh", "Phan Bảo Ngọc"].map((patientName, index) => {
  const completedAt = new Date(now.getTime() - (index + 1) * 15 * 60_000).toISOString();
  return {
    id: `preview-completed-${index + 1}`,
    patientId: `preview-completed-patient-${index + 1}`,
    patientName,
    doctorId: doctor.id,
    doctorName: doctor.fullName,
    status: "COMPLETED",
    startedAt: new Date(Date.parse(completedAt) - 10 * 60_000).toISOString(),
    completedAt,
    createdAt: completedAt,
    updatedAt: completedAt,
  };
});
const queueEntry = { entryId: "preview-entry", patientId: patient.id, patientName: patient.fullName, departmentId: department.id, departmentName: department.name, roomCode: room.id, queueDate: date, queueNumber: "NOI-001", priorityLevel: "WALK_IN", queueStatus: "QUEUED", queueClass: "NORMAL", schedulingLane: "NORMAL", type: "CONSULTATION", effectivePosition: 1, estimatedWaitMinutes: 5, callAttempts: 0, missedCount: 0, scheduledStartAt: timestamp };
const doctorQueue = [
  { patientName: "Nguyễn Minh An", schedulingLane: "PRIORITY", priorityLevel: "PRIORITY", queueClass: "PRIORITY", estimatedWaitMinutes: 3 },
  { patientName: "Trần Ngọc Mai", schedulingLane: "PRIORITY", priorityLevel: "PRIORITY", queueClass: "PRIORITY", queueStatus: "CHECKED_IN" },
  { patientName: "Lê Hoàng Nam", priorityLevel: "APPOINTMENT" },
  { patientName: "Phạm Thu Hương", queueStatus: "CHECKED_IN" },
  { patientName: "Võ Minh Khang" },
  { patientName: "Bùi Thanh Hà", priorityLevel: "APPOINTMENT" },
  { patientName: "Đỗ Gia Bảo", schedulingLane: "RESULT_REVIEW", priorityLevel: "RESULT_REVIEW", consultationPhase: "RESULT_REVIEW" },
  { patientName: "Ngô Ánh Linh", schedulingLane: "RESULT_REVIEW", priorityLevel: "RESULT_REVIEW", consultationPhase: "RESULT_REVIEW" },
  { patientName: "Dương Quang Huy", queueStatus: "CALLED", callAttempts: 1, calledAt: timestamp, effectivePosition: null, estimatedWaitMinutes: null },
  { patientName: "Hồ Khánh Vy", queueStatus: "MISSED", callAttempts: 2, missedCount: 1, missedAt: timestamp, effectivePosition: null, estimatedWaitMinutes: null },
].map((entry, index) => ({
  ...queueEntry,
  entryId: `preview-doctor-entry-${index + 1}`,
  patientId: `preview-queue-patient-${index + 1}`,
  queueNumber: `NOI-${String(index + 1).padStart(3, "0")}`,
  effectivePosition: index + 1,
  estimatedWaitMinutes: 5 + index * 5,
  ...entry,
}));
const text = "Bệnh nhân ho và đau họng. Mạch 76 lần mỗi phút.";
const voiceResult = { transcript: text, transcriptRevision: 1, warnings: [], items: [], modelInfo: {}, prescriptionDraft: { items: [] } };
const timing = { samples: 1, meanMinutes: 5, p50Minutes: 5, p95Minutes: 5 };
const summary = { booked: 3, arrived: 3, scheduledArrivals: 2, walkIns: 1, completed: 2, cancelledBookings: 0, cancellationPercent: 0, missedVisits: 0, missedCalls: 0, reviewQueueEntries: 0, initialWait: timing, reviewWait: timing, consultationDuration: timing, excludedWaitSamples: 0, excludedDurationSamples: 0, consultationsMissingContext: 0 };

export function fixture(path, role, scenario) {
  const normal = scenario !== "empty";
  const list = (...rows) => normal ? rows : [];
  if (path === "/api/session/refresh") return { accessToken: "ui-preview-only" };
  if (path === "/api/auth/me") return { id: doctor.userId, username: "ui-preview", fullName: doctor.fullName, email: "preview@example.invalid", role, department: department.name };
  if (path === "/api/appointments/clinical-context/me") return { userId: doctor.userId, doctorId: doctor.id, doctorName: doctor.fullName, department: department.code, departmentDisplayName: department.name, rooms: [{ roomId: room.id, roomDisplayName: room.displayName }] };
  if (/^\/api\/directory\/staff\/[^/]+\/room-access$/.test(path)) return true;
  if (path === "/api/auth/login-methods") return { passkeys: [], questionId: null };
  if (path === "/api/rag-eval") return { generated_at: timestamp, total_cases: 0, ablation: { profiles_order: [], steps: [], wilcoxon_vs_v0: [] }, ares_ppi: null, hard_negative: null, hnsw: null, stress_test: null, cases: [] };
  if (path === "/api/directory/departments") return list(department);
  if (path === "/api/directory/rooms") return list(room);
  if (/^\/api\/directory\/doctors(?:\/admin)?$/.test(path)) return list(doctor);
  if (path === "/api/consultations/preview-consultation") return consultation;
  if (path === "/api/consultations/handovers") return { coordinator: true, doctors: list(doctor), consultations: list(consultation), handovers: [] };
  if (/^\/api\/consultations\/doctor\/[^/]+\/today$/.test(path)) return list(consultation, ...completedConsultations);
  if (path.startsWith("/api/consultations/doctor/")) return list(consultation);
  if (path === "/api/patients/preview-patient") return patient;
  if (path.startsWith("/api/patients/preview-queue-patient-")) {
    const entry = doctorQueue.find(({ patientId }) => path === `/api/patients/${patientId}`);
    if (entry) return { ...patient, id: entry.patientId, fullName: entry.patientName };
  }
  if (path === "/api/patients/reception/preview-patient") return { ...patient, userId: null, maskedPhone: "•••• 0101" };
  if (path === "/api/queues/hospital-check-in-config") return { id: "preview-site", siteId: "preview", facilityName: "Cơ sở mẫu", latitude: 0, longitude: 0, radiusMeters: 100, maxAccuracyMeters: 30, updatedAt: timestamp };
  if (path === "/api/queues/hospital-check-in-qr") return { siteId: "preview", sessionCode: "MORNING", sessionDate: date, qrToken: "ui-preview-only", expiresAt: "2099-01-01T00:00:00Z" };
  if (/\/api\/patients\/.*\/(?:operational|clinical-context)$/.test(path)) return patient;
  if (/\/api\/emr\/patients\/.*\/summary$/.test(path)) return { patientId: patient.id, records: [], encounters: [], allergies: [] };
  if (/^\/api\/queues\/rooms\/[^/]+\/(?:active|reception)$/.test(path)) {
    const entries = role === "DOCTOR" && path === `/api/queues/rooms/${room.id}/active`
      ? list(...doctorQueue)
      : list(queueEntry);
    const waiting = entries.filter(({ queueStatus }) => queueStatus === "QUEUED" || queueStatus === "CHECKED_IN");
    return {
      departmentId: department.id, departmentName: department.name, roomCode: room.id, queueDate: date,
      entries,
      priorityQueue: waiting.filter(({ schedulingLane }) => schedulingLane === "PRIORITY"),
      normalQueue: waiting.filter(({ schedulingLane }) => schedulingLane === "NORMAL"),
      resultReviewQueue: waiting.filter(({ schedulingLane }) => schedulingLane === "RESULT_REVIEW"),
      recommendedNext: waiting[0] ?? null,
      lastServedLane: null, schedulerVersion: 1, missedPolicy: "REQUEUE_BACK", maxCallAttempts: 2, receptionActive: true,
    };
  }
  if (/^\/api\/queues\/service-points\/[^/]+\/active$/.test(path)) return { servicePointId: path.split("/")[4], queueDate: date, entries: [], recommendedNext: null };
  if (/^\/api\/queues\/rooms\/[^/]+\/config$/.test(path)) return { version: 1, maxCallAttempts: 2, schedulerPolicy: "FIFO", config: { avgConsultationMinutes: 15, nearTurnThreshold: 3, missedPolicy: "REQUEUE_BACK", active: true } };
  if (path.startsWith("/api/appointments/schedules/rooms/")) return { roomId: room.id, version: 1, definition: { effectiveFrom: date, timeZone: "Asia/Ho_Chi_Minh", weekdays: [1, 2, 3, 4, 5], windows: [{ start: "08:00", end: "12:00", slotMinutes: 15, capacity: 1 }], exceptions: [] }, history: [] };
  if (path === "/api/users/staff/roles") return ["DOCTOR", "STAFF", "LAB_TECHNICIAN", "ADMIN"];
  if (path === "/api/users/staff") return { content: [], items: [], totalElements: 0, totalPages: 0, number: 0, page: 0 };
  if (path === "/api/analytics/report") return { from: date, to: date, timezone: "Asia/Ho_Chi_Minh", definitionVersion: "preview", summary, daily: list({ date, metrics: summary }), groups: [], metadata: { dataset: "preview", recordCount: 3, generatedAt: timestamp, first_observed_at: timestamp, last_observed_at: timestamp, rejected_snapshots: 0, sources: [], coverageNote: "Dữ liệu mô phỏng" } };
  if (path === "/api/auth/mail/operations") return { webhookConfigured: false, pendingTooLong: 0, counts: [] };
  if (path === "/api/ai/capabilities") return { voicePrescription: true, clinicalEvidence: true };
  if (path.startsWith("/api/ai/voice-prescription/jobs")) return { jobId: "preview-voice", consultationId: consultation.id, version: 1, transcriptRevision: 1, state: "SUCCEEDED", result: voiceResult, errorCode: null, expiresAt: "2099-01-01T00:00:00Z" };
  if (path === "/api/ai/text-to-clinical-fields" || path === "/api/ai/voice-to-clinical-fields") return { transcriptText: text, extractedFields: { symptoms: consultation.symptoms, heartRate: 76 } };
  if ([
    /^\/api\/ai\/knowledge$/,
    /^\/api\/auth\/identity-document\/pending$/,
    /^\/api\/patients\/profile-links\/reception$/,
    /^\/api\/appointments\/(?:department|patient|follow-ups\/consultations)\//,
    /^\/api\/consultations\/(?:patient|appointment)\//,
    /^\/api\/prescriptions\/(?:consultation\/|patient\/|medicines$)/,
    /^\/api\/labs\/(?:orders\/consultation\/|services$)/,
    /^\/api\/patients\/[^/]+\/health-records$/,
    /^\/api\/directory\/(?:services(?:\/admin)?|staff\/assignments)$/,
    /^\/api\/auth\/staff-passkeys\/accounts$/,
    /^\/api\/consultations\/handovers\/coordinators$/,
  ].some(pattern => pattern.test(path))) return [];
  return undefined;
}
