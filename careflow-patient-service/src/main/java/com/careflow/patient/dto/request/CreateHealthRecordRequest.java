package com.careflow.patient.dto.request;

import com.careflow.patient.model.AllergyStatus;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Data;

import java.math.BigDecimal;
import java.time.LocalDate;

@Data
public class CreateHealthRecordRequest {
    @NotBlank(message = "Title is required")
    @Size(max = 255, message = "Title must not exceed 255 characters")
    private String title;

    @NotNull(message = "Record date is required")
    private LocalDate recordDate;

    @NotBlank(message = "Facility name is required")
    @Size(max = 255, message = "Facility name must not exceed 255 characters")
    private String facilityName;

    private String notes;

    @DecimalMin(value = "0.5", message = "Blood sugar must be between 0.5 and 60.0 mmol/L")
    @DecimalMax(value = "60.0", message = "Blood sugar must be between 0.5 and 60.0 mmol/L")
    private BigDecimal bloodSugar;

    @Size(max = 10, message = "Blood pressure must not exceed 10 characters")
    private String bloodPressure;

    @DecimalMin(value = "30.0", message = "Height must be between 30.0 and 250.0 cm")
    @DecimalMax(value = "250.0", message = "Height must be between 30.0 and 250.0 cm")
    private BigDecimal heightCm;

    @DecimalMin(value = "1.0", message = "Weight must be between 1.0 and 400.0 kg")
    @DecimalMax(value = "400.0", message = "Weight must be between 1.0 and 400.0 kg")
    private BigDecimal weightKg;

    @DecimalMin(value = "20.0", message = "Waist circumference must be between 20.0 and 250.0 cm")
    @DecimalMax(value = "250.0", message = "Waist circumference must be between 20.0 and 250.0 cm")
    private BigDecimal waistCm;

    @Size(max = 5, message = "Blood type must not exceed 5 characters")
    private String bloodType;

    @Min(value = 20, message = "Pulse must be between 20 and 300 bpm")
    @Max(value = 300, message = "Pulse must be between 20 and 300 bpm")
    private Integer pulse;

    @DecimalMin(value = "30.0", message = "Temperature must be between 30.0 and 45.0 °C")
    @DecimalMax(value = "45.0", message = "Temperature must be between 30.0 and 45.0 °C")
    private BigDecimal temperature;

    @Min(value = 5, message = "Respiratory rate must be between 5 and 80 breaths/min")
    @Max(value = 80, message = "Respiratory rate must be between 5 and 80 breaths/min")
    private Integer respiratoryRate;

    private AllergyStatus drugAllergy;
    private AllergyStatus chemicalAllergy;
    private AllergyStatus foodAllergy;
    private AllergyStatus heartDisease;
    private AllergyStatus hypertension;
    private AllergyStatus mentalIllness;
    private AllergyStatus cancer;
    private AllergyStatus asthma;
    private AllergyStatus epilepsy;
    private AllergyStatus tuberculosis;
}
