import 'dart:io';
import 'package:dio/dio.dart';
import '../../providers/auth_provider.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:file_picker/file_picker.dart';
import '../../services/health_record_service.dart';
import '../../utils/api_error_message.dart';
import '../../providers/health_record_provider.dart';
import '../../config/theme.dart';

class HealthRecordFormScreen extends ConsumerStatefulWidget {
  final String patientId;

  const HealthRecordFormScreen({super.key, required this.patientId});

  @override
  ConsumerState<HealthRecordFormScreen> createState() =>
      _HealthRecordFormScreenState();
}

class _HealthRecordFormScreenState
    extends ConsumerState<HealthRecordFormScreen> {
  final _formKey = GlobalKey<FormState>();

  final _titleController = TextEditingController();
  final _dateController = TextEditingController();
  final _facilityController = TextEditingController();
  final _notesController = TextEditingController();

  final _bloodSugarController = TextEditingController();
  final _bloodPressureController = TextEditingController();
  final _heightController = TextEditingController();
  final _weightController = TextEditingController();
  final _waistController = TextEditingController();
  final _pulseController = TextEditingController();
  final _temperatureController = TextEditingController();
  final _respiratoryRateController = TextEditingController();

  String? _bloodType;

  String? _drugAllergy;
  String? _chemicalAllergy;
  String? _foodAllergy;

  String? _heartDisease;
  String? _hypertension;
  String? _mentalIllness;
  String? _cancer;
  String? _asthma;
  String? _epilepsy;
  String? _tuberculosis;

  DateTime? _selectedDate;
  final List<File> _selectedFiles = [];
  bool _isLoading = false;
  CancelToken? _uploadCancel;
  double? _progress;
  String? _screenOwner;
  String? get _owner {
    final auth = ref.read(authProvider);
    return auth.status == AuthStatus.authenticated ? auth.userId : null;
  }

  @override
  void initState() {
    super.initState();
    _screenOwner = _owner;
  }

  @override
  void dispose() {
    _uploadCancel?.cancel();
    for (final controller in [
      _titleController,
      _dateController,
      _facilityController,
      _notesController,
      _bloodSugarController,
      _bloodPressureController,
      _heightController,
      _weightController,
      _waistController,
      _pulseController,
      _temperatureController,
      _respiratoryRateController,
    ]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _calculateBmi() {
    setState(() {});
  }

  String _getBmiText() {
    final h = double.tryParse(_heightController.text);
    final w = double.tryParse(_weightController.text);
    if (h != null && w != null && h > 0) {
      final bmi = w / ((h / 100) * (h / 100));
      return bmi.toStringAsFixed(1);
    }
    return "Chưa có";
  }

  Future<void> _pickFiles() async {
    if (_isLoading || _owner != _screenOwner) return;
    final owner = _owner;
    try {
      final result = await FilePicker.platform.pickFiles(
        allowMultiple: true,
        type: FileType.custom,
        allowedExtensions: ['png', 'jpg', 'jpeg', 'pdf'],
      );
      if (!mounted || owner != _owner || _isLoading || result == null) return;
      final picked = result.files.where((f) => f.path != null).toList();
      if (_selectedFiles.length + picked.length > 5 ||
          picked.any((f) => f.size <= 0 || f.size > 10 * 1024 * 1024)) {
        throw const FormatException('Tối đa 5 tệp, mỗi tệp không quá 10MB.');
      }
      setState(() => _selectedFiles.addAll(picked.map((f) => File(f.path!))));
    } catch (error) {
      if (mounted && owner == _owner) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              error is FormatException
                  ? error.message.toString()
                  : 'Không chọn được tệp. Hãy thử lại.',
            ),
          ),
        );
      }
    }
  }

  Future<void> _selectDate() async {
    final date = await showDatePicker(
      context: context,
      initialDate: DateTime.now(),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (mounted && _owner == _screenOwner && date != null) {
      setState(() {
        _selectedDate = date;
        _dateController.text =
            '${date.day.toString().padLeft(2, '0')}/${date.month.toString().padLeft(2, '0')}/${date.year}';
      });
    }
  }

  Future<void> _submit() async {
    if (_isLoading ||
        _owner == null ||
        _owner != _screenOwner ||
        !_formKey.currentState!.validate()) {
      return;
    }
    final owner = _owner;
    if (ref.read(healthRecordPatientProvider(widget.patientId)).valueOrNull ==
        null) {
      return;
    }
    if (_selectedDate == null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Vui lòng chọn ngày')));
      return;
    }

    final cancel = CancelToken();
    setState(() {
      _isLoading = true;
      _uploadCancel = cancel;
      _progress = null;
    });

    try {
      final data = {
        'title': _titleController.text,
        'recordDate':
            '${_selectedDate!.year.toString().padLeft(4, '0')}-${_selectedDate!.month.toString().padLeft(2, '0')}-${_selectedDate!.day.toString().padLeft(2, '0')}',
        'facilityName': _facilityController.text,
        'notes': _notesController.text,
        'bloodSugar': double.tryParse(_bloodSugarController.text),
        'bloodPressure': _bloodPressureController.text,
        'heightCm': double.tryParse(_heightController.text),
        'weightKg': double.tryParse(_weightController.text),
        'bmi': double.tryParse(_getBmiText()),
        'waistCm': double.tryParse(_waistController.text),
        'bloodType': _bloodType,
        'pulse': int.tryParse(_pulseController.text),
        'temperature': double.tryParse(_temperatureController.text),
        'respiratoryRate': int.tryParse(_respiratoryRateController.text),
        'drugAllergy': _drugAllergy,
        'chemicalAllergy': _chemicalAllergy,
        'foodAllergy': _foodAllergy,
        'heartDisease': _heartDisease,
        'hypertension': _hypertension,
        'mentalIllness': _mentalIllness,
        'cancer': _cancer,
        'asthma': _asthma,
        'epilepsy': _epilepsy,
        'tuberculosis': _tuberculosis,
      };

      final service = ref.read(healthRecordServiceProvider);
      await service.createWithProgress(
        widget.patientId,
        data,
        _selectedFiles.isEmpty ? null : List<File>.from(_selectedFiles),
        cancel: cancel,
        progress: (sent, total) {
          if (mounted && owner == _owner) {
            setState(() => _progress = total > 0 ? sent / total : null);
          }
        },
      );
      if (!mounted || owner != _owner || cancel.isCancelled) return;

      // Invalidate provider so list screen refreshes
      ref.invalidate(healthRecordsProvider(widget.patientId));

      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Tạo hồ sơ sức khỏe thành công!')),
        );
        context.pop();
      }
    } catch (e) {
      if (mounted && owner == _owner) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              e is FormatException
                  ? e.message.toString()
                  : cancel.isCancelled
                  ? 'Đã dừng gửi. Tải lại danh sách để kiểm tra hồ sơ đã được lưu hay chưa.'
                  : ApiErrorMessage.from(
                      e,
                      fallback:
                          'Không thể tạo hồ sơ sức khỏe. Vui lòng thử lại.',
                    ),
            ),
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
          _uploadCancel = null;
          _progress = null;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    ref.listen(authProvider.select((auth) => (auth.status, auth.userId)), (
      previous,
      next,
    ) {
      if (next.$1 != AuthStatus.authenticated || next.$2 != _screenOwner) {
        _uploadCancel?.cancel('Account changed');
      }
    });
    final auth = ref.watch(authProvider);
    if (auth.status != AuthStatus.authenticated ||
        _screenOwner == null ||
        auth.userId != _screenOwner) {
      return const Scaffold(
        body: Center(
          child: Text(
            'Phiên đã thay đổi. Mở lại hồ sơ từ tài khoản đang đăng nhập.',
          ),
        ),
      );
    }
    final selectedPatient = ref.watch(
      healthRecordPatientProvider(widget.patientId),
    );
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        title: const Text(
          'Thêm thông tin sức khỏe',
          style: TextStyle(color: AppColors.textPrimary),
        ),
        backgroundColor: Colors.white,
        iconTheme: const IconThemeData(color: AppColors.textPrimary),
      ),
      body: Form(
        key: _formKey,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            selectedPatient.when(
              loading: () =>
                  const ListTile(title: Text('Đang xác minh hồ sơ đang chọn…')),
              error: (error, stack) => ListTile(
                title: const Text(
                  'Chưa xác minh được hồ sơ. Không gửi dữ liệu lúc này.',
                ),
                trailing: IconButton(
                  tooltip: 'Tải lại hồ sơ',
                  icon: const Icon(Icons.refresh),
                  onPressed: () => ref.invalidate(
                    healthRecordPatientProvider(widget.patientId),
                  ),
                ),
              ),
              data: (patient) => ListTile(
                leading: const Icon(Icons.person_outline),
                title: Text(patient?.fullName ?? 'Cần đăng nhập lại'),
                subtitle: Text(
                  patient?.dateOfBirth == null
                      ? 'Chưa ghi nhận ngày sinh'
                      : 'Năm sinh: ${patient!.dateOfBirth!.year}',
                ),
              ),
            ),
            if (_isLoading) ...[
              LinearProgressIndicator(value: _progress),
              const Padding(
                padding: EdgeInsets.all(8),
                child: Text(
                  'Đang gửi và kiểm tra tệp. Chỉ báo thành công sau khi máy chủ xác nhận.',
                ),
              ),
              TextButton(
                onPressed: () => _uploadCancel?.cancel('User cancelled'),
                child: const Text('Dừng gửi hồ sơ'),
              ),
            ],
            ExpansionTile(
              backgroundColor: Colors.white,
              collapsedBackgroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              collapsedShape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              iconColor: AppColors.primary,
              collapsedIconColor: AppColors.textSecondary,
              title: const Text(
                'Thông tin chung',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              initiallyExpanded: true,
              childrenPadding: const EdgeInsets.all(16),
              children: [
                TextFormField(
                  controller: _titleController,
                  decoration: const InputDecoration(
                    labelText: 'Tiêu đề*',
                    hintText: 'Ví dụ: Khám mắt, tầm soát ung thư',
                    border: OutlineInputBorder(),
                  ),
                  validator: (val) => val == null || val.isEmpty
                      ? 'Vui lòng nhập tiêu đề'
                      : null,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _dateController,
                  decoration: const InputDecoration(
                    labelText: 'Ngày*',
                    suffixIcon: Icon(Icons.calendar_today),
                    border: OutlineInputBorder(),
                  ),
                  readOnly: true,
                  onTap: _selectDate,
                  validator: (val) =>
                      val == null || val.isEmpty ? 'Vui lòng chọn ngày' : null,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _facilityController,
                  decoration: const InputDecoration(
                    labelText: 'Tên cơ sở y tế*',
                    hintText: 'Nhập cơ sở y tế',
                    border: OutlineInputBorder(),
                  ),
                  validator: (val) => val == null || val.isEmpty
                      ? 'Vui lòng nhập tên cơ sở'
                      : null,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _notesController,
                  decoration: const InputDecoration(
                    labelText: 'Ghi chú',
                    hintText: 'Ghi chú chung cho đợt khám',
                    border: OutlineInputBorder(),
                  ),
                  maxLines: 3,
                ),
                const SizedBox(height: 16),
                InkWell(
                  onTap: _pickFiles,
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(24),
                    decoration: BoxDecoration(
                      color: AppColors.primarySurface,
                      border: Border.all(
                        color: AppColors.primary,
                        style: BorderStyle.solid,
                      ),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Column(
                      children: const [
                        Icon(
                          Icons.upload_file_rounded,
                          size: 32,
                          color: AppColors.primary,
                        ),
                        SizedBox(height: 8),
                        Text(
                          'Chọn hình ảnh hoặc tệp',
                          style: TextStyle(
                            color: AppColors.primary,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                if (_selectedFiles.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    children: _selectedFiles
                        .map(
                          (f) => Chip(
                            label: Text(f.path.split('/').last),
                            onDeleted: () {
                              setState(() => _selectedFiles.remove(f));
                            },
                          ),
                        )
                        .toList(),
                  ),
                ],
                const SizedBox(height: 8),
                const Text(
                  'PDF, JPEG hoặc PNG · tối đa 5 tệp · 10MB mỗi tệp',
                  style: TextStyle(fontSize: 12, color: Colors.grey),
                ),
              ],
            ),

            const SizedBox(height: 12),

            ExpansionTile(
              backgroundColor: Colors.white,
              collapsedBackgroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              collapsedShape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              iconColor: AppColors.primary,
              collapsedIconColor: AppColors.textSecondary,
              title: const Text(
                'Chỉ số sức khỏe',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              childrenPadding: const EdgeInsets.all(16),
              children: [
                TextFormField(
                  controller: _bloodSugarController,
                  decoration: const InputDecoration(
                    labelText: 'Đường huyết (mmol/L)',
                    hintText: '8.0',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _bloodPressureController,
                  decoration: const InputDecoration(
                    labelText: 'Huyết áp (mmHg)',
                    hintText: '120/80',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        controller: _heightController,
                        decoration: const InputDecoration(
                          labelText: 'Chiều cao (cm)',
                          border: OutlineInputBorder(),
                        ),
                        keyboardType: TextInputType.number,
                        onChanged: (v) => _calculateBmi(),
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: TextFormField(
                        controller: _weightController,
                        decoration: const InputDecoration(
                          labelText: 'Cân nặng (kg)',
                          border: OutlineInputBorder(),
                        ),
                        keyboardType: TextInputType.number,
                        onChanged: (v) => _calculateBmi(),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                TextFormField(
                  decoration: InputDecoration(
                    labelText: 'BMI',
                    hintText: _getBmiText(),
                    border: const OutlineInputBorder(),
                  ),
                  readOnly: true,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _waistController,
                  decoration: const InputDecoration(
                    labelText: 'Vòng bụng (cm)',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                DropdownButtonFormField<String>(
                  decoration: const InputDecoration(
                    labelText: 'Nhóm máu',
                    border: OutlineInputBorder(),
                  ),
                  initialValue: _bloodType,
                  items: ['A', 'B', 'AB', 'O']
                      .map((e) => DropdownMenuItem(value: e, child: Text(e)))
                      .toList(),
                  onChanged: (v) => setState(() => _bloodType = v),
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _pulseController,
                  decoration: const InputDecoration(
                    labelText: 'Mạch (lần/phút)',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _temperatureController,
                  decoration: const InputDecoration(
                    labelText: 'Nhiệt độ (°C)',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.number,
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _respiratoryRateController,
                  decoration: const InputDecoration(
                    labelText: 'Nhịp thở (lần/phút)',
                    border: OutlineInputBorder(),
                  ),
                  keyboardType: TextInputType.number,
                ),
              ],
            ),

            const SizedBox(height: 12),

            ExpansionTile(
              backgroundColor: Colors.white,
              collapsedBackgroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              collapsedShape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              iconColor: AppColors.primary,
              collapsedIconColor: AppColors.textSecondary,
              title: const Text(
                'Tiền sử gia đình',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              childrenPadding: const EdgeInsets.all(16),
              children: [
                _buildRadioGroup(
                  'Dị ứng thuốc',
                  _drugAllergy,
                  (v) => setState(() => _drugAllergy = v),
                ),
                _buildRadioGroup(
                  'Dị ứng hóa chất',
                  _chemicalAllergy,
                  (v) => setState(() => _chemicalAllergy = v),
                ),
                _buildRadioGroup(
                  'Dị ứng thực phẩm',
                  _foodAllergy,
                  (v) => setState(() => _foodAllergy = v),
                ),
              ],
            ),

            const SizedBox(height: 12),

            ExpansionTile(
              backgroundColor: Colors.white,
              collapsedBackgroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              collapsedShape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: AppColors.cardBorder),
              ),
              iconColor: AppColors.primary,
              collapsedIconColor: AppColors.textSecondary,
              title: const Text(
                'Tiền sử Bệnh tật gia đình',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
              childrenPadding: const EdgeInsets.all(16),
              children: [
                _buildRadioGroup(
                  'Tim mạch',
                  _heartDisease,
                  (v) => setState(() => _heartDisease = v),
                ),
                _buildRadioGroup(
                  'Tăng huyết áp',
                  _hypertension,
                  (v) => setState(() => _hypertension = v),
                ),
                _buildRadioGroup(
                  'Tâm thần',
                  _mentalIllness,
                  (v) => setState(() => _mentalIllness = v),
                ),
                _buildRadioGroup(
                  'Ung thư',
                  _cancer,
                  (v) => setState(() => _cancer = v),
                ),
                _buildRadioGroup(
                  'Hen suyễn',
                  _asthma,
                  (v) => setState(() => _asthma = v),
                ),
                _buildRadioGroup(
                  'Động kinh',
                  _epilepsy,
                  (v) => setState(() => _epilepsy = v),
                ),
                _buildRadioGroup(
                  'Lao',
                  _tuberculosis,
                  (v) => setState(() => _tuberculosis = v),
                ),
              ],
            ),

            const SizedBox(height: 24),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed: () => context.pop(),
                    style: OutlinedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(vertical: 16),
                      side: const BorderSide(color: AppColors.primary),
                    ),
                    child: const Text(
                      'Hủy',
                      style: TextStyle(color: AppColors.primary),
                    ),
                  ),
                ),
                const SizedBox(width: 16),
                Expanded(
                  child: ElevatedButton(
                    onPressed: _isLoading || selectedPatient.valueOrNull == null
                        ? null
                        : _submit,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      padding: const EdgeInsets.symmetric(vertical: 16),
                    ),
                    child: _isLoading
                        ? const SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                            ),
                          )
                        : const Text(
                            'Hoàn tất',
                            style: TextStyle(
                              color: Colors.white,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildRadioGroup(
    String title,
    String? groupValue,
    ValueChanged<String?> onChanged,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        SegmentedButton<String>(
          segments: const [
            ButtonSegment(value: 'YES', label: Text('Có')),
            ButtonSegment(value: 'NO', label: Text('Không')),
            ButtonSegment(value: 'UNKNOWN', label: Text('Không biết')),
          ],
          selected: groupValue != null ? {groupValue} : {},
          emptySelectionAllowed: true,
          onSelectionChanged: (values) =>
              onChanged(values.isEmpty ? null : values.first),
          style: SegmentedButton.styleFrom(
            selectedBackgroundColor: AppColors.primarySurface,
            selectedForegroundColor: AppColors.primaryDark,
          ),
        ),
        const Divider(),
      ],
    );
  }
}
