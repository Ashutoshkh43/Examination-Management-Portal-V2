<template>
  <div class="container-fluid py-3">
    <div class="d-flex justify-content-between align-items-center mb-3">
      <div>
        <div class="small text-muted mb-1">Home / Examiner / Evaluate Student</div>
        <h4 class="fw-bold mb-0">Student Evaluation</h4>
      </div>
      <RouterLink class="btn btn-outline-secondary btn-sm" to="/examiner/booked-students">
        Back to Booked Students
      </RouterLink>
    </div>

    <div v-if="message" class="alert alert-success py-2">{{ message }}</div>
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-primary"></div>
      <p class="text-muted mt-2">Loading evaluation form...</p>
    </div>

    <template v-else-if="student && examination">
      <div class="card mb-3">
        <div class="card-body">
          <div class="row g-3">
            <div class="col-md-4">
              <div class="small text-muted">Student</div>
              <div class="fw-semibold">{{ student.fullname }}</div>
              <div class="small text-secondary">{{ student.registration_number || '-' }}</div>
            </div>
            <div class="col-md-4">
              <div class="small text-muted">Examination</div>
              <div class="fw-semibold">{{ examination.examination_name }}</div>
              <div class="small text-secondary">{{ examination.course_code }} — {{ examination.course_name }}</div>
            </div>
            <div class="col-md-4">
              <div class="small text-muted">Slot &amp; Maximum Marks</div>
              <div class="fw-semibold">{{ booking.slot_date }} ({{ booking.start_time }}–{{ booking.end_time }})</div>
              <div class="small text-secondary">Max Marks: {{ examination.maximum_marks }}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-body">
          <form @submit.prevent="submitEvaluation">
            <div v-if="rubrics.length > 0" class="table-responsive mb-3">
              <table class="table table-sm align-middle">
                <thead class="table-light">
                  <tr>
                    <th>Criterion</th>
                    <th>Description</th>
                    <th>Weightage</th>
                    <th>Max Marks</th>
                    <th style="width: 160px;">Marks Obtained *</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="rubric in rubrics" :key="rubric.id">
                    <td class="fw-semibold">{{ rubric.criterion_name }}</td>
                    <td class="text-muted small">{{ rubric.description || '-' }}</td>
                    <td>{{ rubric.weightage != null ? `${rubric.weightage}%` : '-' }}</td>
                    <td>{{ rubric.maximum_marks }}</td>
                    <td>
                      <input
                        v-model.number="rubric.marks_obtained"
                        type="number"
                        class="form-control form-control-sm"
                        min="0"
                        :max="rubric.maximum_marks"
                        step="0.5"
                        :disabled="saving || examination.results_published"
                        required
                      >
                    </td>
                  </tr>
                </tbody>
                <tfoot>
                  <tr class="table-light">
                    <th colspan="4" class="text-end">Total Marks</th>
                    <th>{{ computedTotal }} / {{ examination.maximum_marks }}</th>
                  </tr>
                </tfoot>
              </table>
            </div>

            <div v-else class="mb-3">
              <div class="alert alert-info py-2">
                No rubric criteria are defined for this examination. Enter total marks directly.
              </div>
              <label class="form-label">Total Marks (out of {{ examination.maximum_marks }}) *</label>
              <input
                v-model.number="manualTotalMarks"
                type="number"
                class="form-control"
                style="max-width: 240px;"
                min="0"
                :max="examination.maximum_marks"
                step="0.5"
                :disabled="saving || examination.results_published"
                required
              >
            </div>

            <div class="mb-3">
              <label class="form-label">Examiner Remarks</label>
              <textarea
                v-model.trim="remarks"
                class="form-control"
                rows="3"
                placeholder="Enter feedback and evaluation remarks"
                :disabled="saving || examination.results_published"
              ></textarea>
            </div>

            <div class="d-flex justify-content-end gap-2">
              <RouterLink class="btn btn-secondary btn-sm" to="/examiner/booked-students">
                Cancel
              </RouterLink>
              <button
                type="submit"
                class="btn btn-primary btn-sm"
                :disabled="saving || examination.results_published"
              >
                {{ saving ? 'Submitting...' : 'Submit Evaluation' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { apiRequest } from '../../services/api.js'

const route = useRoute()
const router = useRouter()

const loading = ref(true)
const saving = ref(false)
const error = ref('')
const message = ref('')

const booking = ref(null)
const student = ref(null)
const examination = ref(null)
const rubrics = ref([])
const manualTotalMarks = ref(0)
const remarks = ref('')

const computedTotal = computed(() => {
  const sum = rubrics.value.reduce((acc, r) => acc + (Number(r.marks_obtained) || 0), 0)
  return Math.round(sum * 100) / 100
})

async function loadEvaluation() {
  loading.value = true
  error.value = ''
  try {
    const data = await apiRequest(`/examiner/bookings/${route.params.bookingId}/evaluation`)
    booking.value = data.booking
    student.value = data.student
    examination.value = data.examination
    rubrics.value = data.rubrics || []
    if (data.evaluation) {
      manualTotalMarks.value = data.evaluation.total_marks ?? 0
      remarks.value = data.evaluation.remarks || ''
    }
  } catch (err) {
    error.value = err.message || 'Could not load evaluation details.'
  } finally {
    loading.value = false
  }
}

async function submitEvaluation() {
  error.value = ''
  message.value = ''

  if (rubrics.value.length > 0) {
    for (const r of rubrics.value) {
      const val = Number(r.marks_obtained)
      if (Number.isNaN(val) || val < 0 || val > r.maximum_marks) {
        error.value = `Marks for "${r.criterion_name}" must be between 0 and ${r.maximum_marks}.`
        return
      }
    }
    if (computedTotal.value > examination.value.maximum_marks) {
      error.value = `Total marks (${computedTotal.value}) cannot exceed ${examination.value.maximum_marks}.`
      return
    }
  } else {
    const val = Number(manualTotalMarks.value)
    if (Number.isNaN(val) || val < 0 || val > examination.value.maximum_marks) {
      error.value = `Total marks must be between 0 and ${examination.value.maximum_marks}.`
      return
    }
  }

  saving.value = true
  try {
    const payload = rubrics.value.length > 0
      ? {
          rubric_marks: rubrics.value.map(r => ({
            rubric_id: r.id,
            marks_obtained: Number(r.marks_obtained)
          })),
          remarks: remarks.value
        }
      : {
          total_marks: Number(manualTotalMarks.value),
          remarks: remarks.value
        }

    const result = await apiRequest(`/examiner/bookings/${route.params.bookingId}/evaluation`, {
      method: 'POST',
      body: JSON.stringify(payload)
    })
    message.value = result.message || 'Evaluation submitted successfully.'
    setTimeout(() => router.push('/examiner/booked-students'), 800)
  } catch (err) {
    error.value = err.message || 'Could not submit evaluation.'
  } finally {
    saving.value = false
  }
}

onMounted(loadEvaluation)
</script>
