<template>
  <div class="container-fluid p-3">
    <!-- Breadcrumb -->
    <div class="small text-secondary mb-1">Home / admin / Reports</div>

    <!-- Page header -->
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h3 class="mb-0">Reports &amp; Statistics</h3>
      <button
        class="btn btn-outline-secondary btn-sm"
        :disabled="loading"
        @click="loadReports"
      >
        Refresh
      </button>
    </div>

    <!-- Error banner -->
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <!-- Monthly PDF Report Generator -->
    <div class="card mb-3">
      <div class="card-body d-flex flex-wrap align-items-end gap-3">
        <div>
          <label class="form-label small mb-1">Month</label>
          <select v-model.number="selectedMonth" class="form-select form-select-sm">
            <option v-for="m in 12" :key="m" :value="m">{{ m }}</option>
          </select>
        </div>
        <div>
          <label class="form-label small mb-1">Year</label>
          <input
            v-model.number="selectedYear"
            type="number"
            min="2020"
            max="2100"
            class="form-control form-control-sm"
            style="width: 100px"
          />
        </div>
        <button
          class="btn btn-primary btn-sm"
          :disabled="generatingPdf"
          @click="generateMonthlyPdf"
        >
          {{ generatingPdf ? 'Generating PDF...' : 'Generate Monthly PDF' }}
        </button>
        <button
          v-if="pdfJobStatus === 'Completed' && pdfJobId"
          class="btn btn-success btn-sm"
          @click="downloadMonthlyPdf"
        >
          Download PDF
        </button>
        <span v-if="pdfStatusText" class="small text-secondary">
          {{ pdfStatusText }}
        </span>
        <div class="ms-auto d-flex align-items-center gap-2">
          <button
            class="btn btn-outline-primary btn-sm"
            :disabled="exportingCsv"
            @click="exportCsv"
          >
            {{ exportingCsv ? 'Exporting CSV...' : 'Export CSV' }}
          </button>
          <button
            v-if="csvJobStatus === 'Completed' && csvJobId"
            class="btn btn-success btn-sm"
            @click="downloadCsv"
          >
            Download CSV
          </button>
          <span v-if="csvStatusText" class="small text-secondary">
            {{ csvStatusText }}
          </span>
        </div>
      </div>
    </div>

    <!-- Summary cards -->
    <div class="row g-3 mb-3">
      <div
        v-for="card in summaryCards"
        :key="card.label"
        class="col-6 col-lg-3"
      >
        <div class="card h-100">
          <div class="card-body">
            <div class="small text-secondary">{{ card.label }}</div>
            <div class="fs-4 fw-bold">{{ card.value }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Charts: examinations by type & bookings by status -->
    <div class="row g-3 mb-3">
      <div class="col-lg-6">
        <div class="card h-100">
          <div class="card-body">
            <h5 class="h6 fw-bold">Examinations by Type</h5>

            <div
              v-for="item in report.examinations_by_type || []"
              :key="item.label"
              class="mb-3"
            >
              <div class="d-flex justify-content-between small mb-1">
                <span>{{ item.label }}</span>
                <span>{{ item.count }}</span>
              </div>
              <div class="progress">
                <div
                  class="progress-bar"
                  :style="{ width: percentOfTotal(item.count, report.examinations_by_type) }"
                />
              </div>
            </div>

            <p
              v-if="!report.examinations_by_type?.length"
              class="text-secondary small mb-0"
            >
              No examination data.
            </p>
          </div>
        </div>
      </div>

      <div class="col-lg-6">
        <div class="card h-100">
          <div class="card-body">
            <h5 class="h6 fw-bold">Bookings by Status</h5>

            <div
              v-for="item in report.bookings_by_status || []"
              :key="item.label"
              class="mb-3"
            >
              <div class="d-flex justify-content-between small mb-1">
                <span>{{ item.label }}</span>
                <span>{{ item.count }}</span>
              </div>
              <div class="progress">
                <div
                  class="progress-bar bg-success"
                  :style="{ width: percentOfTotal(item.count, report.bookings_by_status) }"
                />
              </div>
            </div>

            <p
              v-if="!report.bookings_by_status?.length"
              class="text-secondary small mb-0"
            >
              No booking data.
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- Tables: examiner activity, monthly summary, student performance -->
    <div class="row g-3">
      <!-- Most Active Examiners -->
      <div class="col-lg-6">
        <div class="card h-100">
          <div class="card-body">
            <h5 class="h6 fw-bold">Most Active Examiners</h5>
            <div class="table-responsive">
              <table class="table table-sm">
                <thead>
                  <tr>
                    <th>Examiner</th>
                    <th>Slots</th>
                    <th>Bookings</th>
                    <th>Evaluations</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="row in report.examiner_activity || []"
                    :key="row.examiner_name"
                  >
                    <td>{{ row.examiner_name }}</td>
                    <td>{{ row.slots }}</td>
                    <td>{{ row.bookings }}</td>
                    <td>{{ row.evaluations }}</td>
                  </tr>
                  <tr v-if="!report.examiner_activity?.length">
                    <td colspan="4" class="text-secondary">No examiner activity.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- Monthly Examination Summary -->
      <div class="col-lg-6">
        <div class="card h-100">
          <div class="card-body">
            <h5 class="h6 fw-bold">Monthly Examination Summary</h5>
            <div class="table-responsive">
              <table class="table table-sm">
                <thead>
                  <tr>
                    <th>Month</th>
                    <th>Slots</th>
                    <th>Bookings</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="row in report.monthly_summary || []"
                    :key="row.month"
                  >
                    <td>{{ row.month }}</td>
                    <td>{{ row.slots }}</td>
                    <td>{{ row.bookings }}</td>
                  </tr>
                  <tr v-if="!report.monthly_summary?.length">
                    <td colspan="3" class="text-secondary">No historical slot data.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <!-- Student Performance -->
      <div class="col-12">
        <div class="card">
          <div class="card-body">
            <h5 class="h6 fw-bold">Student Performance</h5>
            <div class="table-responsive">
              <table class="table table-sm">
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Result</th>
                    <th>Performance</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="(row, index) in report.student_performance || []"
                    :key="`${row.student_name}-${index}`"
                  >
                    <td>{{ row.student_name }}</td>
                    <td>{{ row.percentage }}%</td>
                    <td>
                      <div class="progress">
                        <div
                          class="progress-bar"
                          :style="{ width: clampPercentage(row.percentage) }"
                        />
                      </div>
                    </td>
                  </tr>
                  <tr v-if="!report.student_performance?.length">
                    <td colspan="3" class="text-secondary">No evaluated students.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../../services/api.js'

/* ------------------------------------------------------------------
 * State
 * ---------------------------------------------------------------- */
const report = ref({})
const loading = ref(false)
const error = ref('')

const now = new Date()
const selectedMonth = ref(now.getMonth() + 1)
const selectedYear = ref(now.getFullYear())
const generatingPdf = ref(false)
const pdfJobId = ref(null)
const pdfJobStatus = ref('')
const pdfStatusText = ref('')
const exportingCsv = ref(false)
const csvJobId = ref(null)
const csvJobStatus = ref('')
const csvStatusText = ref('')

function pollMonthlyPdfStatus(jobId) {
  let attempts = 0
  const maxAttempts = 10
  const timer = setInterval(async () => {
    attempts += 1
    try {
      const data = await apiRequest(`/admin/reports/monthly/status/${jobId}`)
      pdfJobStatus.value = data.status
      pdfStatusText.value = `Status: ${data.status}`
      if (data.status === 'Completed') {
        clearInterval(timer)
        generatingPdf.value = false
      } else if (data.status === 'Failed') {
        clearInterval(timer)
        generatingPdf.value = false
        error.value = data.error_message || 'Monthly PDF generation failed.'
      } else if (attempts >= maxAttempts) {
        clearInterval(timer)
        generatingPdf.value = false
        pdfStatusText.value = ''
        error.value = 'PDF generation timed out. Check that Redis and the Celery worker are running.'
      }
    } catch (err) {
      clearInterval(timer)
      generatingPdf.value = false
      error.value = err.message || 'Unable to check PDF status.'
    }
  }, 1500)
}

async function generateMonthlyPdf() {
  error.value = ''
  generatingPdf.value = true
  pdfJobStatus.value = 'Pending'
  pdfStatusText.value = 'Status: Pending'
  try {
    const data = await apiRequest('/admin/reports/monthly', {
      method: 'POST',
      body: JSON.stringify({
        year: selectedYear.value,
        month: selectedMonth.value,
      }),
    })
    pdfJobId.value = data.job_id
    if (data.status === 'Completed') {
      pdfJobStatus.value = 'Completed'
      pdfStatusText.value = data.cached ? 'Status: Completed (cached)' : 'Status: Completed'
      generatingPdf.value = false
      return
    }
    pollMonthlyPdfStatus(data.job_id)
  } catch (err) {
    generatingPdf.value = false
    pdfStatusText.value = ''
    error.value = err.message || 'Unable to start monthly PDF generation.'
  }
}

async function downloadMonthlyPdf() {
  if (!pdfJobId.value) return
  try {
    const token = localStorage.getItem('emp_token') || ''
    const response = await fetch(
      `http://127.0.0.1:5000/api/admin/reports/monthly/download/${pdfJobId.value}`,
      { headers: { 'Authentication-Token': token } }
    )
    if (!response.ok) {
      throw new Error('Failed to download PDF.')
    }
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `monthly_report_${selectedYear.value}_${String(selectedMonth.value).padStart(2, '0')}.pdf`
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (err) {
    error.value = err.message || 'Unable to download PDF.'
  }
}

function pollCsvStatus(jobId) {
  let attempts = 0
  const maxAttempts = 10
  const timer = setInterval(async () => {
    attempts += 1
    try {
      const data = await apiRequest(`/admin/exports/csv/status/${jobId}`)
      csvJobStatus.value = data.status
      csvStatusText.value = `CSV: ${data.status}`
      if (data.status === 'Completed') {
        clearInterval(timer)
        exportingCsv.value = false
      } else if (data.status === 'Failed') {
        clearInterval(timer)
        exportingCsv.value = false
        error.value = data.error_message || 'CSV export failed.'
      } else if (attempts >= maxAttempts) {
        clearInterval(timer)
        exportingCsv.value = false
        csvStatusText.value = ''
        error.value = 'CSV export timed out. Check that Redis and the Celery worker are running.'
      }
    } catch (err) {
      clearInterval(timer)
      exportingCsv.value = false
      error.value = err.message || 'Unable to check CSV status.'
    }
  }, 1500)
}

async function exportCsv() {
  error.value = ''
  exportingCsv.value = true
  csvJobStatus.value = 'Pending'
  csvStatusText.value = 'CSV: Pending'
  try {
    const data = await apiRequest('/admin/exports/csv', { method: 'POST' })
    csvJobId.value = data.job_id
    if (data.status === 'Completed') {
      csvJobStatus.value = 'Completed'
      csvStatusText.value = data.cached ? 'CSV: Completed (cached)' : 'CSV: Completed'
      exportingCsv.value = false
      return
    }
    pollCsvStatus(data.job_id)
  } catch (err) {
    exportingCsv.value = false
    csvStatusText.value = ''
    error.value = err.message || 'Unable to start CSV export.'
  }
}

async function downloadCsv() {
  if (!csvJobId.value) return
  try {
    const token = localStorage.getItem('emp_token') || ''
    const response = await fetch(
      `http://127.0.0.1:5000/api/admin/exports/csv/download/${csvJobId.value}`,
      { headers: { 'Authentication-Token': token } }
    )
    if (!response.ok) {
      throw new Error('Failed to download CSV.')
    }
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `examination_records_job_${csvJobId.value}.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  } catch (err) {
    error.value = err.message || 'Unable to download CSV.'
  }
}

/* ------------------------------------------------------------------
 * Derived data
 * ---------------------------------------------------------------- */
const summaryCards = computed(() => [
  {
    label: 'Examinations Conducted',
    value: report.value.examinations_conducted || 0
  },
  {
    label: 'Students Evaluated',
    value: report.value.students_evaluated || 0
  },
  {
    label: 'Completed Bookings',
    value: report.value.completed_bookings || 0
  },
  {
    label: 'Pending Evaluations',
    value: report.value.pending_evaluations || 0
  }
])

/* ------------------------------------------------------------------
 * Helpers
 * ---------------------------------------------------------------- */

/**
 * Convert a count into a percentage of the total across all rows.
 * Returns a CSS-friendly string like "42.5%". Falls back to "0%"
 * when the total is zero.
 */
function percentOfTotal(value, rows = []) {
  const total = rows.reduce((sum, row) => sum + row.count, 0)
  return total ? `${(value / total) * 100}%` : '0%'
}

/**
 * Clamp a numeric percentage between 0 and 100 and return it
 * as a CSS width value.
 */
function clampPercentage(value) {
  return `${Math.min(100, Math.max(0, value))}%`
}

/* ------------------------------------------------------------------
 * Data loading
 * ---------------------------------------------------------------- */
async function loadReports() {
  loading.value = true
  error.value = ''

  try {
    report.value = await apiRequest('/admin/reports')
  } catch (err) {
    error.value = err.message || 'Could not load reports.'
  } finally {
    loading.value = false
  }
}

onMounted(loadReports)
</script>