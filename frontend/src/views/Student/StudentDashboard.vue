
<template>
  <div class="container-fluid dashboard-page">
    <div class="breadcrumb-text mb-2">
      Home / student / Dashboard
    </div>

    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h5 class="fw-bold mb-0">Dashboard</h5>
      <div class="d-flex flex-wrap gap-2">
        <RouterLink class="btn btn-outline-primary btn-sm" to="/student/examinations">
          Browse Examinations
        </RouterLink>
        <RouterLink class="btn btn-outline-primary btn-sm" to="/student/bookings">
          Booking History
        </RouterLink>
        <RouterLink class="btn btn-outline-primary btn-sm" to="/student/results">
          Published Results
        </RouterLink>
      </div>
    </div>

    <div v-if="error" class="alert alert-danger">
      {{ error }}
    </div>

    <div v-if="success" class="alert alert-success">
      {{ success }}
    </div>
    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-primary"></div>
      <p class="text-muted mt-2">Loading dashboard...</p>
    </div>

    <div v-else>
      <div class="row g-3 mb-3">
        <div class="col-12 col-sm-6 col-xl-3">
          <div class="stat-card">
            <div>Available Examinations</div>
            <h3>{{ stats.available_examinations }}</h3>
          </div>
        </div>

        <div class="col-12 col-sm-6 col-xl-3">
          <div class="stat-card">
            <div>My Bookings</div>
            <h3>{{ stats.my_bookings }}</h3>
          </div>
        </div>

        <div class="col-12 col-sm-6 col-xl-3">
          <div class="stat-card">
            <div>Upcoming Examinations</div>
            <h3>{{ stats.upcoming_examinations }}</h3>
          </div>
        </div>

        <div class="col-12 col-sm-6 col-xl-3">
          <div class="stat-card">
            <div>Published Results</div>
            <h3>{{ stats.published_results }}</h3>
          </div>
        </div>
      </div>

      <div class="dashboard-panel mb-3">
        <div class="panel-title">Upcoming Examinations</div>

        <div class="table-responsive">
          <table class="table dashboard-table mb-0">
            <thead>
              <tr>
                <th>Exam Name</th>
                <th>Course</th>
                <th>Date &amp; Time</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="booking in upcomingBookings" :key="booking.booking_id">
                <td>{{ booking.examination_name }}</td>
                <td>{{ booking.course_code }}</td>
                <td>{{ formatSlot(booking) }}</td>
                <td>
                  <span :class="statusClass(booking.status)">
                    {{ booking.status }}
                  </span>
                </td>
                <td>
                  <div class="d-flex gap-1">
                    <button
                      class="btn btn-sm btn-outline-primary"
                      @click="viewBooking(booking)"
                    >
                      View
                    </button>

                    <button
                      class="btn btn-sm btn-outline-danger"
                      :disabled="!booking.can_cancel || cancellingId === booking.booking_id"
                      @click="cancelBooking(booking)"
                    >
                      {{ cancellingId === booking.booking_id ? 'Cancelling...' : 'Cancel' }}
                    </button>
                  </div>
                </td>
              </tr>

              <tr v-if="upcomingBookings.length === 0">
                <td colspan="5" class="text-center text-muted py-4">
                  No upcoming examinations.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="dashboard-panel">
        <div class="panel-title">Recent Bookings</div>

        <div class="table-responsive">
          <table class="table dashboard-table mb-0">
            <thead>
              <tr>
                <th>Exam Name</th>
                <th>Course</th>
                <th>Slot Date &amp; Time</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="booking in recentBookings" :key="booking.booking_id">
                <td>{{ booking.examination_name }}</td>
                <td>{{ booking.course_code }}</td>
                <td>{{ formatSlot(booking) }}</td>
                <td>
                  <span :class="statusClass(booking.status)">
                    {{ booking.status }}
                  </span>
                </td>
                <td>
                  <div class="d-flex gap-1">
                    <button
                      class="btn btn-sm btn-outline-primary"
                      @click="viewBooking(booking)"
                    >
                      View
                    </button>

                    <button
                      class="btn btn-sm btn-outline-danger"
                      :disabled="!booking.can_cancel || cancellingId === booking.booking_id"
                      @click="cancelBooking(booking)"
                    >
                      {{ cancellingId === booking.booking_id ? 'Cancelling...' : 'Cancel' }}
                    </button>
                  </div>
                </td>
              </tr>

              <tr v-if="recentBookings.length === 0">
                <td colspan="5" class="text-center text-muted py-4">
                  You have not made any bookings yet.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div
      v-if="selectedBooking"
      class="modal-backdrop-custom"
      @click.self="selectedBooking = null"
    >
      <div class="booking-modal">
        <div class="d-flex justify-content-between align-items-center mb-3">
          <h5 class="fw-bold mb-0">Booking Details</h5>
          <button
            class="btn-close"
            aria-label="Close"
            @click="selectedBooking = null"
          ></button>
        </div>

        <div class="detail-row">
          <span>Examination</span>
          <strong>{{ selectedBooking.examination_name }}</strong>
        </div>

        <div class="detail-row">
          <span>Examination Type</span>
          <strong>{{ selectedBooking.examination_type }}</strong>
        </div>

        <div class="detail-row">
          <span>Course</span>
          <strong>{{ selectedBooking.course_code }}</strong>
        </div>

        <div class="detail-row">
          <span>Date &amp; Time</span>
          <strong>{{ formatSlot(selectedBooking) }}</strong>
        </div>

        <div class="detail-row">
          <span>Examiner</span>
          <strong>{{ selectedBooking.examiner_name }}</strong>
        </div>

        <div class="detail-row">
          <span>Booking Status</span>
          <strong>{{ selectedBooking.status }}</strong>
        </div>

        <div class="detail-row">
          <span>Booking Date</span>
          <strong>{{ selectedBooking.booking_date }}</strong>
        </div>

        <div v-if="selectedBooking.meeting_link" class="detail-row">
          <span>Meeting Link</span>
          <a
            :href="selectedBooking.meeting_link"
            target="_blank"
            rel="noopener noreferrer"
          >
            Join Meeting
          </a>
        </div>

        <div class="text-end mt-4">
          <button
            class="btn btn-secondary btn-sm"
            @click="selectedBooking = null"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { apiRequest } from '../../services/api.js'

const loading = ref(true)
const error = ref('')
const success = ref('')
const cancellingId = ref(null)
const selectedBooking = ref(null)

const stats = ref({
  available_examinations: 0,
  my_bookings: 0,
  upcoming_examinations: 0,
  published_results: 0
})

const upcomingBookings = ref([])
const recentBookings = ref([])

async function loadDashboard() {
  loading.value = true
  error.value = ''

  try {
    const data = await apiRequest('/student/dashboard')

    stats.value = data.stats
    upcomingBookings.value = data.upcoming_bookings || []
    recentBookings.value = data.recent_bookings || []
  } catch (err) {
    error.value = err.message || 'Could not load the student dashboard.'
  } finally {
    loading.value = false
  }
}

function formatSlot(booking) {
  return `${booking.slot_date} ${booking.start_time}-${booking.end_time}`
}

function statusClass(status) {
  if (status === 'Booked') return 'status-badge status-booked'
  if (status === 'Completed') return 'status-badge status-completed'
  if (status === 'Cancelled') return 'status-badge status-cancelled'
  return 'status-badge'
}

function viewBooking(booking) {
  selectedBooking.value = booking
}

async function cancelBooking(booking) {
  const confirmed = window.confirm(
    `Are you sure you want to cancel ${booking.examination_name}?`
  )

  if (!confirmed) return

  cancellingId.value = booking.booking_id
  error.value = ''
  success.value = ''

  try {
    const data = await apiRequest(
      `/student/bookings/${booking.booking_id}`,
      { method: 'DELETE' }
    )

    success.value = data.message || 'Booking cancelled successfully.'
    selectedBooking.value = null
    await loadDashboard()
  } catch (err) {
    error.value = err.message || 'Could not cancel the booking.'
  } finally {
    cancellingId.value = null
  }
}

onMounted(loadDashboard)
</script>

<style scoped>
.dashboard-page {
  padding: 15px;
  color: #092c5c;
}

.breadcrumb-text {
  color: #64748b;
  font-size: 13px;
}

.stat-card,
.dashboard-panel {
  background: #fff;
  border: 1px solid #d9e1ec;
  border-radius: 6px;
}

.stat-card {
  min-height: 88px;
  padding: 16px;
  font-size: 14px;
}

.stat-card h3 {
  margin: 4px 0 0;
  color: #082b59;
  font-size: 25px;
  font-weight: 700;
}

.dashboard-panel {
  padding: 16px;
}

.panel-title {
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 0;
}

.dashboard-table {
  color: #092c5c;
  font-size: 13px;
  vertical-align: middle;
}

.dashboard-table thead th {
  background: #f0f4f9;
  color: #24446b;
  font-weight: 600;
  white-space: nowrap;
  padding: 9px 10px;
}

.dashboard-table tbody td {
  padding: 9px 10px;
  border-color: #e0e7f0;
  white-space: nowrap;
}

.status-badge {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.status-booked {
  background: #dbeafe;
  color: #174ea6;
}

.status-completed {
  background: #e5e7eb;
  color: #374151;
}

.status-cancelled {
  background: #fee2e2;
  color: #991b1b;
}

.modal-backdrop-custom {
  position: fixed;
  inset: 0;
  z-index: 1050;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 15px;
  background: rgba(15, 23, 42, 0.5);
}

.booking-modal {
  width: 100%;
  max-width: 520px;
  padding: 22px;
  border-radius: 8px;
  background: #fff;
  box-shadow: 0 10px 35px rgba(0, 0, 0, 0.2);
}

.detail-row {
  display: flex;
  justify-content: space-between;
  gap: 15px;
  padding: 10px 0;
  border-bottom: 1px solid #e5e7eb;
  font-size: 14px;
}

.detail-row span {
  color: #64748b;
}

.detail-row strong {
  text-align: right;
  overflow-wrap: anywhere;
}

@media (max-width: 576px) {
  .detail-row {
    flex-direction: column;
    gap: 3px;
  }

  .detail-row strong {
    text-align: left;
  }
}
</style>
