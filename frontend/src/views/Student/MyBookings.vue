<template>
  <div class="container-fluid p-3">
    <div class="small text-secondary mb-1">Home / student / My Bookings</div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h3 class="mb-0">My Bookings &amp; Examination History</h3>
      <button class="btn btn-outline-primary btn-sm" :disabled="loading" @click="loadBookings">
        Refresh
      </button>
    </div>

    <div v-if="message" class="alert alert-success py-2">{{ message }}</div>
    <div v-if="error" class="alert alert-danger py-2">{{ error }}</div>

    <div class="card mb-3">
      <div class="card-body d-flex flex-wrap gap-2">
        <input
          v-model="search"
          class="form-control search-input"
          type="search"
          placeholder="Search examination, course, or examiner..."
          aria-label="Search bookings"
        >
        <select v-model="statusFilter" class="form-select filter-select">
          <option value="">All Statuses</option>
          <option value="Booked">Booked</option>
          <option value="Completed">Completed</option>
          <option value="Cancelled">Cancelled</option>
        </select>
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
                <th>Schedule</th>
                <th>Examiner</th>
                <th>Booking Status</th>
                <th>Evaluation</th>
                <th>Marks</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loading">
                <td colspan="8" class="text-center py-4">Loading bookings...</td>
              </tr>
              <tr v-else-if="filteredBookings.length === 0">
                <td colspan="8" class="text-center text-secondary py-4">
                  {{ bookings.length ? 'No bookings match these filters.' : 'You have not booked any examinations yet.' }}
                </td>
              </tr>
              <tr v-for="booking in filteredBookings" :key="booking.booking_id">
                <td class="fw-semibold">
                  {{ booking.examination_name }}
                  <div class="small text-secondary">{{ booking.examination_type }}</div>
                </td>
                <td>{{ booking.course_code }}</td>
                <td>
                  {{ booking.slot_date }}<br>
                  <small class="text-secondary">{{ booking.start_time }}–{{ booking.end_time }}</small>
                </td>
                <td>{{ booking.examiner_name }}</td>
                <td>
                  <span class="badge rounded-pill" :class="statusClass(booking.status)">
                    {{ booking.status }}
                  </span>
                </td>
                <td>{{ booking.evaluation_status }}</td>
                <td>
                  <span v-if="booking.results_published && booking.total_marks != null">
                    {{ booking.total_marks }} / {{ booking.maximum_marks }}
                  </span>
                  <span v-else class="text-secondary">—</span>
                </td>
                <td>
                  <div class="d-flex gap-1">
                    <button class="btn btn-outline-primary btn-sm" @click="selected = booking">
                      View
                    </button>
                    <button
                      class="btn btn-outline-danger btn-sm"
                      :disabled="!booking.can_cancel || cancellingId === booking.booking_id"
                      @click="cancelBooking(booking)"
                    >
                      {{ cancellingId === booking.booking_id ? 'Cancelling...' : 'Cancel' }}
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Booking Details Modal -->
    <div v-if="selected" class="modal d-block" tabindex="-1" role="dialog" aria-modal="true" @click.self="selected = null">
      <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Booking &amp; Examination Details</h5>
            <button class="btn-close" aria-label="Close" @click="selected = null" />
          </div>
          <div class="modal-body">
            <p><strong>Examination:</strong> {{ selected.examination_name }} ({{ selected.examination_type }})</p>
            <p><strong>Course:</strong> {{ selected.course_code }}</p>
            <p><strong>Date &amp; Time:</strong> {{ selected.slot_date }}, {{ selected.start_time }}–{{ selected.end_time }}</p>
            <p><strong>Examiner:</strong> {{ selected.examiner_name }}</p>
            <p><strong>Booking Status:</strong> {{ selected.status }}</p>
            <p><strong>Examination Status:</strong> {{ selected.examination_status }}</p>
            <p><strong>Booked On:</strong> {{ selected.booking_date }}</p>
            <div v-if="selected.history?.length" class="mb-3">
              <strong>Booking History:</strong>
              <ul class="mt-2 mb-0 ps-3">
                <li v-for="(event, index) in selected.history" :key="event.date + index" class="mb-2">
                  <span class="fw-semibold">{{ event.status }}</span> · {{ event.date }}
                  <div v-if="event.slot_date" class="small text-secondary">{{ event.slot_date }} {{ event.start_time }}–{{ event.end_time }}</div>
                  <div v-if="event.details" class="small text-secondary">{{ event.details }}</div>
                </li>
              </ul>
            </div>
            <p v-if="selected.cancellation_reason"><strong>Cancellation Note:</strong> {{ selected.cancellation_reason }}</p>
            <p v-if="selected.meeting_link">
              <strong>Meeting Link:</strong>
              <a :href="selected.meeting_link" target="_blank" rel="noopener noreferrer" class="ms-1">Join Meeting</a>
            </p>
            <p v-if="selected.results_published">
              <strong>Marks:</strong> {{ selected.total_marks }} / {{ selected.maximum_marks }}
            </p>
            <p v-if="selected.results_published && selected.remarks" class="mb-0">
              <strong>Examiner Remarks:</strong> {{ selected.remarks }}
            </p>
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

const bookings = ref([])
const search = ref('')
const statusFilter = ref('')
const loading = ref(false)
const cancellingId = ref(null)
const error = ref('')
const message = ref('')
const selected = ref(null)

const filteredBookings = computed(() => {
  const q = search.value.trim().toLowerCase()
  return bookings.value.filter(row =>
    (!statusFilter.value || row.status === statusFilter.value)
    && `${row.examination_name} ${row.course_code} ${row.examiner_name} ${row.slot_date}`
      .toLowerCase()
      .includes(q)
  )
})

function statusClass(status) {
  return {
    Booked: 'text-bg-primary',
    Completed: 'text-bg-success',
    Cancelled: 'text-bg-secondary'
  }[status] || 'text-bg-secondary'
}

async function loadBookings() {
  loading.value = true
  error.value = ''
  try {
    const data = await apiRequest('/student/bookings')
    bookings.value = data.bookings || []
  } catch (err) {
    error.value = err.message || 'Could not load bookings.'
  } finally {
    loading.value = false
  }
}

async function cancelBooking(booking) {
  if (!window.confirm(`Cancel your booking for ${booking.examination_name}?`)) return

  cancellingId.value = booking.booking_id
  error.value = ''
  message.value = ''
  try {
    const data = await apiRequest(`/student/bookings/${booking.booking_id}`, {
      method: 'DELETE'
    })
    message.value = data.message || 'Booking cancelled successfully.'
    await loadBookings()
  } catch (err) {
    error.value = err.message || 'Could not cancel booking.'
  } finally {
    cancellingId.value = null
  }
}

onMounted(loadBookings)
</script>

<style scoped>
.search-input {
  max-width: 300px;
}
.filter-select {
  max-width: 190px;
}
</style>
