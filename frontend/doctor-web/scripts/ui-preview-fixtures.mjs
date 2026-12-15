const now = new Date();
const timestamp = now.toISOString();
const date = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Ho_Chi_Minh" }).format(now);
const department = { id: "preview-department", code: "NOI_TONG_QUAT", name: "Nội tổng quát", isActive: true };
const room = { id: "ROOM-01", departmentCode: department.code, displayName: "Phòng khám 01", roomType: "CONSULTATION", isActive: true };
const doctor = { id: "preview-doctor", userId: "preview-user", fullName: "Bác sĩ mô phỏng", departmentCode: department.code, departmentName: department.name, assignedRoomId: room.id, isActive: true };
const patient = { id: "preview-patient", fullName: "Bệnh nhân mẫu", dateOfBirth: "1988-05-15", gender: "MALE", allergies: [], medicalHistory: "Dữ liệu mô phỏng" };
const prescriptionPatients = [
  { id: "f0000001-0000-0000-0000-000000000001", fullName: "Mai Gia Hân", dateOfBirth: "1991-04-18", gender: "FEMALE" },
  { id: "f0000001-0000-0000-0000-000000000002", fullName: "Lâm Đức Minh", dateOfBirth: "1978-09-26", gender: "MALE" },
];
const previousVisit = new Date(now.getTime() - 7 * 86_400_000).toISOString();
const prescriptions = [
  { patientIndex: 0, status: "DRAFT", diagnosis: "Ho và đau họng", createdAt: timestamp, medicineCount: 1 },
  { patientIndex: 0, status: "CONFIRMED", diagnosis: "Viêm mũi", createdAt: previousVisit, medicineCount: 2 },
  { patientIndex: 1, status: "CONFIRMED", diagnosis: "Đau đầu", createdAt: previousVisit, medicineCount: 1 },
].map(({ patientIndex, medicineCount, ...prescription }, index) => ({
  ...prescription,
  id: `DEMO-00${index + 1}`,
  consultationId: `preview-prescription-consultation-${index + 1}`,
  patientId: prescriptionPatients[patientIndex].id,
  doctorId: doctor.userId,
  notes: "Đơn thuốc mô phỏng.",
  updatedAt: prescription.createdAt,
  items: Array.from({ length: medicineCount }, (_, itemIndex) => ({
    id: `preview-prescription-item-${index + 1}-${itemIndex + 1}`,
    medicineName: `Thuốc mẫu ${itemIndex + 1}`,
    medicineCode: `MAU-${itemIndex + 1}`,
    unit: "viên",
    dosage: "1 viên / lần",
    frequency: "1 lần/ngày",
    timing: "Sau ăn",
    duration: 3,
    quantity: 3,
    createdAt: prescription.createdAt,
  })),
}));
const consultation = { id: "preview-consultation", patientId: patient.id, patientName: patient.fullName, doctorId: doctor.id, doctorName: doctor.fullName, status: "IN_PROGRESS", symptoms: "Ho và đau họng", temperature: 37.2, heartRate: 76, bloodPressure: "115/75", spo2: 98, startedAt: timestamp, createdAt: timestamp, updatedAt: timestamp };
const sendingDoctor = { ...doctor, id: "preview-sending-doctor", userId: "preview-sending-user", fullName: "BS. Nguyễn Thu Hà" };
const handoverPatient = { ...patient, id: "preview-handover-patient", fullName: "Lê Minh Châu" };
const handoverConsultation = {
  ...consultation,
  id: "preview-handover-consultation",
  patientId: handoverPatient.id,
  patientName: handoverPatient.fullName,
  doctorId: sendingDoctor.userId,
  doctorName: sendingDoctor.fullName,
  authoredByDoctorId: sendingDoctor.userId,
  authoredByDoctorName: sendingDoctor.fullName,
  status: "AWAITING_CLS",
};
export const incomingHandover = {
  id: "preview-incoming-handover",
  consultationId: handoverConsultation.id,
  patientId: handoverPatient.id,
  patientName: handoverPatient.fullName,
  fromDoctorId: sendingDoctor.userId,
  fromDoctorName: sendingDoctor.fullName,
  toDoctorId: doctor.userId,
  toDoctorName: doctor.fullName,
  initiatedBy: sendingDoctor.userId,
  roomId: room.id,
  reason: "Bàn giao cuối ca trực.",
  situation: "Bệnh nhân đang chờ kết quả xét nghiệm.",
  background: "Đã ghi nhận triệu chứng và sinh hiệu trong ca khám.",
  assessment: "Chưa hoàn tất đánh giá vì kết quả chưa có.",
  recommendation: "Kiểm tra kết quả khi được công bố và tiếp tục ca khám.",
  exceptional: false,
  status: "PENDING",
  createdAt: timestamp,
};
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

export function fixture(path, role, scenario, handover = incomingHandover) {
  const normal = scenario !== "empty";
  const list = (...rows) => normal ? rows : [];
  const receivedCase = role === "DOCTOR" && normal && handover.status === "ACCEPTED"
    ? { ...handoverConsultation, doctorId: doctor.userId, doctorName: doctor.fullName }
    : null;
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
  if (receivedCase && path === `/api/consultations/${receivedCase.id}`) return receivedCase;
  if (receivedCase && path === `/api/patients/${handoverPatient.id}`) return handoverPatient;
  if (path === "/api/consultations/handovers") {
    const workspace = { coordinator: true, doctors: list(doctor), consultations: list(consultation), handovers: [] };
    if (role !== "DOCTOR") return workspace;
    return {
      ...workspace,
      doctors: list(doctor, sendingDoctor),
      consultations: list({ ...consultation, doctorId: doctor.userId }, ...(receivedCase ? [receivedCase] : [])),
      handovers: list(handover),
    };
  }
  if (/^\/api\/consultations\/doctor\/[^/]+\/today$/.test(path)) return list(consultation, ...completedConsultations);
  if (path.startsWith("/api/consultations/doctor/")) return list(consultation);
  if (role === "DOCTOR" && path.startsWith("/api/prescriptions/patient/")) {
    const patientId = path.split("/").at(-1);
    return list(...prescriptions.filter(prescription => prescription.patientId === patientId));
  }
  const prescriptionPatient = prescriptionPatients.find(({ id }) => path === `/api/patients/${id}`);
  if (role === "DOCTOR" && normal && prescriptionPatient) return prescriptionPatient;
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
