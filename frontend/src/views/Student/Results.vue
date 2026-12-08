<template>
  <div class="container-fluid p-3">
    <div class="small text-secondary mb-1">Home / student / Results</div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h3 class="mb-0">Published Results &amp; Feedback</h3>
      <button class="btn btn-outline-primary btn-sm" :disabled="loading" @click="loadResults">
        Refresh
      </button>
    </div>

    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <div class="row g-3 mb-3">
      <div class="col-6 col-md-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="small text-secondary">Published Results</div>
            <div class="fs-4 fw-bold">{{ results.length }}</div>
          </div>
        </div>
      </div>
      <div class="col-6 col-md-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="small text-secondary">Average Score</div>
            <div class="fs-4 fw-bold">{{ averagePercentage }}%</div>
          </div>
        </div>
      </div>
      <div class="col-12 col-md-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="small text-secondary">Highest Score</div>
            <div class="fs-4 fw-bold">{{ highestPercentage }}%</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="card-body p-3">
        <div class="table-responsive">
          <table class="table table-sm align-middle mb-0">
            <thead class="table-light">
              <tr>
                <th>Examination</th>
                <th>Course</th>
                <th>Date</th>
                <th>Examiner</th>
                <th>Score</th>
                <th>Percentage</th>
                <th>Remarks</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loading">
                <td colspan="8" class="text-center py-4">Loading results...</td>
              </tr>
              <tr v-else-if="results.length === 0">
                <td colspan="8" class="text-center text-secondary py-4">
                  No published results available yet.
                </td>
              </tr>
              <tr v-for="row in results" :key="row.booking_id">
                <td class="fw-semibold">{{ row.examination_name }}</td>
                <td>{{ row.course_code }}</td>
                <td>{{ row.slot_date }}</td>
                <td>{{ row.examiner_name }}</td>
                <td>{{ row.total_marks }} / {{ row.maximum_marks }}</td>
                <td>
                  <span class="badge text-bg-success">{{ row.percentage }}%</span>
                </td>
                <td class="text-muted small">{{ row.remarks || '—' }}</td>
                <td>
                  <button class="btn btn-outline-primary btn-sm" @click="selected = row">
                    View Details
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Result Breakdown Modal -->
    <div v-if="selected" class="modal d-block" tabindex="-1" role="dialog" aria-modal="true" @click.self="selected = null">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Evaluation Breakdown</h5>
            <button class="btn-close" aria-label="Close" @click="selected = null" />
          </div>
          <div class="modal-body">
            <p><strong>Examination:</strong> {{ selected.examination_name }} ({{ selected.course_code }})</p>
            <p><strong>Examiner:</strong> {{ selected.examiner_name }}</p>
            <p><strong>Date:</strong> {{ selected.slot_date }} · {{ selected.start_time }}–{{ selected.end_time }}</p>
            <p><strong>Total Marks:</strong> {{ selected.total_marks }} / {{ selected.maximum_marks }} ({{ selected.percentage }}%)</p>

            <div class="table-responsive mb-3">
              <table class="table table-sm">
                <thead class="table-light">
                  <tr>
                    <th>Criterion</th>
                    <th>Marks Obtained</th>
                    <th>Maximum</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(criterion, idx) in selected.criteria" :key="idx">
                    <td>{{ criterion.criterion_name }}</td>
                    <td>{{ criterion.marks_obtained }}</td>
                    <td>{{ criterion.maximum_marks }}</td>
                  </tr>
                  <tr v-if="!selected.criteria?.length">
                    <td colspan="3" class="text-secondary text-center">No criterion breakdown recorded.</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <p class="mb-0"><strong>Examiner Feedback:</strong> {{ selected.remarks || 'No remarks provided.' }}</p>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary btn-sm" @click="selected = null">Close</button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="selected" class="modal-backdrop show" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../../services/api.js'

const results = ref([])
const loading = ref(false)
const error = ref('')
const selected = ref(null)

const averagePercentage = computed(() => {
  if (!results.value.length) return 0
  const sum = results.value.reduce((acc, r) => acc + (r.percentage || 0), 0)
  return (sum / results.value.length).toFixed(1)
})

const highestPercentage = computed(() => {
  if (!results.value.length) return 0
  return Math.max(...results.value.map(r => r.percentage || 0))
})

async function loadResults() {
  loading.value = true
  error.value = ''
  try {
    const data = await apiRequest('/student/results')
    results.value = data.results || []
  } catch (err) {
    error.value = err.message || 'Could not load results.'
  } finally {
    loading.value = false
  }
}

onMounted(loadResults)
</script>
