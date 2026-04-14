import React, { useState } from 'react';
import { View, Text, TouchableOpacity, TextInput, StyleSheet, Modal, ScrollView } from 'react-native';
import { createReport, ReportReason } from '../api/reports';

interface ReportModalProps {
  visible: boolean;
  capsuleId: number;
  onClose: () => void;
  onSuccess: () => void;
}

const REASONS: { value: ReportReason; label: string }[] = [
  { value: 'SPAM', label: '垃圾广告' },
  { value: 'FALSE_INFO', label: '虚假信息' },
  { value: 'INAPPROPRIATE', label: '不当内容' },
  { value: 'COPYRIGHT', label: '侵权内容' },
  { value: 'OTHER', label: '其他' },
];

export function ReportModal({ visible, capsuleId, onClose, onSuccess }: ReportModalProps) {
  const [reason, setReason] = useState<ReportReason>('SPAM');
  const [details, setDetails] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedReason, setSelectedReason] = useState<ReportReason>('SPAM');

  const handleSubmit = async () => {
    if (loading) return;
    setLoading(true);
    try {
      await createReport({
        capsule_id: capsuleId,
        reason: selectedReason,
        details: selectedReason === 'OTHER' ? details : undefined,
      });
      onSuccess();
      onClose();
      // Reset state
      setSelectedReason('SPAM');
      setDetails('');
    } catch (error) {
      console.error('Failed to submit report:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.overlay}>
        <View style={styles.modal}>
          <Text style={styles.title}>Report Capsule</Text>

          <ScrollView style={styles.reasonsList}>
            {REASONS.map((r) => (
              <TouchableOpacity
                key={r.value}
                style={[styles.option, selectedReason === r.value && styles.optionSelected]}
                onPress={() => setSelectedReason(r.value)}
              >
                <View style={[styles.radio, selectedReason === r.value && styles.radioSelected]}>
                  {selectedReason === r.value && <View style={styles.radioInner} />}
                </View>
                <Text style={styles.optionLabel}>{r.label}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>

          {selectedReason === 'OTHER' && (
            <TextInput
              style={styles.detailsInput}
              placeholder="Please provide details..."
              value={details}
              onChangeText={setDetails}
              multiline
              maxLength={500}
            />
          )}

          <View style={styles.buttons}>
            <TouchableOpacity style={styles.cancelBtn} onPress={onClose}>
              <Text style={styles.cancelText}>Cancel</Text>
            </TouchableOpacity>
            <TouchableOpacity
              style={[styles.submitBtn, loading && styles.submitBtnDisabled]}
              onPress={handleSubmit}
              disabled={loading}
            >
              <Text style={styles.submitText}>Submit Report</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.5)',
    justifyContent: 'center',
    padding: 20,
  },
  modal: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 20,
    maxHeight: '80%',
  },
  title: {
    fontSize: 18,
    fontWeight: '700',
    marginBottom: 16,
    textAlign: 'center',
  },
  reasonsList: {
    marginBottom: 12,
  },
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 8,
    borderRadius: 8,
  },
  optionSelected: {
    backgroundColor: '#F5F5F5',
  },
  radio: {
    width: 20,
    height: 20,
    borderRadius: 10,
    borderWidth: 2,
    borderColor: '#666',
    marginRight: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  radioSelected: {
    borderColor: '#2f95dc',
  },
  radioInner: {
    width: 10,
    height: 10,
    borderRadius: 5,
    backgroundColor: '#2f95dc',
  },
  optionLabel: {
    fontSize: 16,
    color: '#333',
  },
  detailsInput: {
    borderWidth: 1,
    borderColor: '#E0E0E0',
    borderRadius: 8,
    padding: 12,
    marginTop: 12,
    minHeight: 80,
    fontSize: 14,
    textAlignVertical: 'top',
  },
  buttons: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 12,
    marginTop: 20,
  },
  cancelBtn: {
    paddingVertical: 10,
    paddingHorizontal: 16,
  },
  cancelText: {
    color: '#666',
    fontSize: 16,
  },
  submitBtn: {
    backgroundColor: '#2f95dc',
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 8,
  },
  submitBtnDisabled: {
    opacity: 0.6,
  },
  submitText: {
    color: '#fff',
    fontWeight: '600',
    fontSize: 16,
  },
});
