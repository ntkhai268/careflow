import { api } from "./api";

export interface CreateConsultationRequest {
  appointmentId?: string | null;
  queueEntryId?: string;
  patientId: string;
  doctorId: string;
}

export interface UpdateConsultationRequest {
  clearVitals?: ("TEMPERATURE" | "BLOOD_PRESSURE" | "HEART_RATE" | "SPO2" | "HEIGHT" | "WEIGHT")[];
  temperature?: number;
  bloodPressure?: string;
  heartRate?: number;
  spo2?: number;
  height?: number;
  weight?: number;
  symptoms?: string;
  clinicalNotes?: string;
  icd10Code?: string;
  icd10Name?: string;
  diagnosis?: string;
}

export interface ConsultationResponse {
  id: string;
  appointmentId?: string;
  queueEntryId?: string;
  patientId: string;
  patientName?: string;
  doctorId: string;
  doctorName?: string;
  authoredByDoctorId?: string;
  authoredByDoctorName?: string;
  temperature?: number;
  bloodPressure?: string;
  heartRate?: number;
  spo2?: number;
  height?: number;
  weight?: number;
  symptoms?: string;
  clinicalNotes?: string;
  icd10Code?: string;
  icd10Name?: string;
  diagnosis?: string;
  status: "IN_PROGRESS" | "AWAITING_CLS" | "AWAITING_REVIEW" | "READY_TO_COMPLETE" | "COMPLETED" | "CANCELLED" | "TRANSFERRED";
  startedAt: string;
  completedAt?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ClinicalFinalization { consultation: ConsultationResponse; queueCompleted: boolean; appointmentCompleted: boolean; complete: boolean; pendingSteps: string[] }

export const consultationApi = {
  finalizeVisit: (id: string) => api.post<ClinicalFinalization>(`/api/consultations/${id}/finalize`, {}),
  createConsultation: (data: CreateConsultationRequest) => 
    api.post<ConsultationResponse>("/api/consultations", data),
    
  getConsultation: (id: string) => 
    api.get<ConsultationResponse>(`/api/consultations/${id}`),
    
  updateConsultation: (id: string, data: UpdateConsultationRequest) => 
    api.put<ConsultationResponse>(`/api/consultations/${id}`, data),
    
  updateStatus: (id: string, status: string) =>
    api.put<ConsultationResponse>(`/api/consultations/${id}/status`, { status }),

  updateClinicalData: (id: string, data: UpdateConsultationRequest) =>
    api.put<ConsultationResponse>(`/api/consultations/${id}/clinical-data`, data),

  waitForResults: (id: string) =>
    api.post<ConsultationResponse>(`/api/consultations/${id}/wait-for-results`, {}),

  resume: (id: string) =>
    api.post<ConsultationResponse>(`/api/consultations/${id}/resume`, {}),

  completeConsultation: (id: string) => 
    api.post<ConsultationResponse>(`/api/consultations/${id}/complete`, {}),
    
  getByPatient: (patientId: string) => 
    api.get<ConsultationResponse[]>(`/api/consultations/patient/${patientId}`),
    
  getByDoctor: (doctorId: string) => 
    api.get<ConsultationResponse[]>(`/api/consultations/doctor/${doctorId}`),

  getByAppointment: (appointmentId: string) =>
    api.get<ConsultationResponse[]>(`/api/consultations/appointment/${appointmentId}`),
    
  getTodayByDoctor: (doctorId: string) => 
    api.get<ConsultationResponse[]>(`/api/consultations/doctor/${doctorId}/today`),
};
