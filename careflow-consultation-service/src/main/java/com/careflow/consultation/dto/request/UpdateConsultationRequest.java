package com.careflow.consultation.dto.request;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.math.BigDecimal;
import java.util.Set;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class UpdateConsultationRequest {

    public enum VitalField { TEMPERATURE, BLOOD_PRESSURE, HEART_RATE, SPO2, HEIGHT, WEIGHT }

    private Set<VitalField> clearVitals;

    // Sinh hiệu (Vital Signs)
    @DecimalMin(value = "30.0", message = "Nhiệt độ cơ thể phải từ 30.0 đến 45.0 °C")
    @DecimalMax(value = "45.0", message = "Nhiệt độ cơ thể phải từ 30.0 đến 45.0 °C")
    private BigDecimal temperature;

    @Size(max = 20, message = "Huyết áp không được vượt quá 20 ký tự")
    private String bloodPressure;

    @Min(value = 20, message = "Nhịp tim phải từ 20 đến 300 bpm")
    @Max(value = 300, message = "Nhịp tim phải từ 20 đến 300 bpm")
    private Integer heartRate;

    @Min(value = 0, message = "SpO2 phải nằm trong khoảng 0 - 100%")
    @Max(value = 100, message = "SpO2 phải nằm trong khoảng 0 - 100%")
    private Integer spo2;

    @DecimalMin(value = "30.0", message = "Chiều cao phải từ 30.0 đến 250.0 cm")
    @DecimalMax(value = "250.0", message = "Chiều cao phải từ 30.0 đến 250.0 cm")
    private BigDecimal height;

    @DecimalMin(value = "1.0", message = "Cân nặng phải từ 1.0 đến 400.0 kg")
    @DecimalMax(value = "400.0", message = "Cân nặng phải từ 1.0 đến 400.0 kg")
    private BigDecimal weight;

    // Lâm sàng (Clinical)
    private String symptoms;
    private String clinicalNotes;

    // Chẩn đoán (Diagnosis)
    @Size(max = 10, message = "Mã ICD-10 tối đa 10 ký tự")
    private String icd10Code;

    @Size(max = 500, message = "Tên ICD-10 tối đa 500 ký tự")
    private String icd10Name;

    private String diagnosis;
}
