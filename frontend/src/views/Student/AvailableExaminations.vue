<template>
  <div class="container-fluid p-3">
    <div class="small text-secondary mb-1">Home / student / Available Examinations</div>
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <h3 class="mb-0">Available Examinations</h3>
      <button class="btn btn-outline-primary btn-sm" :disabled="loading" @click="loadData">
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
          placeholder="Search by exam name or course..."
          aria-label="Search examinations"
        >
        <select v-model="courseFilter" class="form-select filter-select">
          <option value="">All Courses</option>
          <option v-for="course in courses" :key="course.id" :value="String(course.id)">
            {{ course.course_code }} — {{ course.course_name }}
          </option>
        </select>
        <select v-model="typeFilter" class="form-select filter-select">
          <option value="">All Types</option>
          <option value="Viva">Viva</option>
          <option value="Practical">Practical</option>
          <option value="Project Demo">Project Demo</option>
          <option value="Assessment">Assessment</option>
        </select>
        <select v-model="statusFilter" class="form-select filter-select">
          <option value="">All Statuses</option>
          <option value="Booking Open">Booking Open</option>
          <option value="Slot Creation">Slot Creation</option>
          <option value="Closed">Closed</option>
          <option value="Completed">Completed</option>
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
                <th>Type</th>
                <th>Duration</th>
                <th>Max Marks</th>
                <th>Booking Window</th>
                <th>Available Seats</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loading">
                <td colspan="9" class="text-center py-4">Loading examinations...</td>
              </tr>
              <tr v-else-if="filteredExaminations.length === 0">
                <td colspan="9" class="text-center text-secondary py-4">No examinations found.</td>
              </tr>
              <tr v-for="exam in filteredExaminations" :key="exam.id">
                <td class="fw-semibold">{{ exam.examination_name }}</td>
                <td>{{ exam.course_code }} — {{ exam.course_name }}</td>
                <td>{{ exam.examination_type }}</td>
                <td>{{ exam.duration }} mins</td>
                <td>{{ exam.maximum_marks }}</td>
                <td class="small">
                  {{ formatDateTime(exam.slot_booking_start) }}<br>
                  to {{ formatDateTime(exam.slot_booking_end) }}
                </td>
                <td>{{ exam.total_available_seats }} ({{ exam.available_slot_count }} slots)</td>
                <td>
                  <span class="badge rounded-pill" :class="statusClass(exam.status)">
                    {{ exam.status }}
                  </span>
                </td>
                <td>
                  <div class="d-flex align-items-center gap-2">
                    <button class="btn btn-outline-primary btn-sm" @click="openSlots(exam)">
                      {{ exam.booking_open && !exam.my_booking ? 'View Slots & Book' : 'View Slots' }}
                    </button>
                    <span v-if="exam.my_booking" class="badge text-bg-info">
                      {{ exam.my_booking.status }}
                    </span>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Available Slots Modal -->
    <div v-if="selectedExam" class="modal d-block" tabindex="-1" role="dialog" aria-modal="true" @click.self="closeModal">
      <div class="modal-dialog modal-dialog-centered modal-lg modal-dialog-scrollable">
        <div class="modal-content">
          <div class="modal-header">
            <div>
              <h5 class="modal-title mb-0">{{ selectedExam.examination_name }} — Slots</h5>
              <small class="text-secondary">{{ selectedExam.course_code }} · {{ selectedExam.examination_type }}</small>
            </div>
            <button class="btn-close" :disabled="bookingBusy" aria-label="Close" @click="closeModal" />
          </div>
          <div class="modal-body">
            <div v-if="modalError" class="alert alert-danger py-2">{{ modalError }}</div>            <div v-if="selectedExam.my_booking" class="alert alert-info py-2">
              You have already booked a slot for this examination.
            </div>
            <div v-else-if="!selectedExam.booking_open" class="alert alert-warning py-2">
              Slot booking is currently closed for this examination.
            </div>

            <div v-if="slotsLoading" class="text-center py-4">
              <div class="spinner-border text-primary"></div>
              <p class="text-muted mt-2 mb-0">Loading available slots...</p>
            </div>

            <div v-else class="table-responsive">
              <table class="table table-sm align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Examiner</th>
                    <th>Seats</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="slot in slots" :key="slot.id">
                    <td>{{ slot.date }}</td>
                    <td>{{ slot.start_time }}–{{ slot.end_time }}</td>
                    <td>{{ slot.examiner_name }}</td>
                    <td>{{ slot.available_seats }} / {{ slot.capacity }}</td>
                    <td>
                      <span class="badge rounded-pill" :class="slotStatusClass(slot.status)">
                        {{ slot.status }}
                      </span>
                    </td>
                    <td>
                      <span v-if="slot.is_booked_by_me" class="badge text-bg-primary">Your Slot</span>
                      <button
                        v-else
                        class="btn btn-primary btn-sm"
                        :disabled="bookingBusy || !slot.can_book"
                        @click="bookSlot(slot)"
                      >
                        {{ bookingSlotId === slot.id ? 'Booking...' : 'Book Slot' }}
                      </button>
                    </td>
                  </tr>
                  <tr v-if="slots.length === 0">
                    <td colspan="6" class="text-center text-secondary py-4">
                      No slots available for this examination yet.
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-secondary btn-sm" :disabled="bookingBusy" @click="closeModal">Close</button>
          </div>
        </div>
      </div>
    </div>
    <div v-if="selectedExam" class="modal-backdrop show" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../../services/api.js'

const examinations = ref([])
const courses = ref([])
const search = ref('')
const courseFilter = ref('')
const typeFilter = ref('')
const statusFilter = ref('')
const loading = ref(false)
const error = ref('')
const message = ref('')

const selectedExam = ref(null)
const slots = ref([])
const slotsLoading = ref(false)
const bookingBusy = ref(false)
const bookingSlotId = ref(null)
const modalError = ref('')

const filteredExaminations = computed(() => {
  const q = search.value.trim().toLowerCase()
  return examinations.value.filter(exam => {
    const matchesText = `${exam.id} ${exam.examination_name} ${exam.course_code} ${exam.course_name} ${exam.examination_type}`
      .toLowerCase()
      .includes(q)
    return matchesText
      && (!courseFilter.value || String(exam.course_id) === courseFilter.value)
      && (!typeFilter.value || exam.examination_type === typeFilter.value)
      && (!statusFilter.value || exam.status === statusFilter.value)
  })
})

function statusClass(status) {
  return {
    'Booking Open': 'text-bg-success',
    'Slot Creation': 'text-bg-primary',
    Closed: 'text-bg-secondary',
    Completed: 'text-bg-dark'
  }[status] || 'text-bg-secondary'
}

function slotStatusClass(status) {
  return {
    Available: 'text-bg-success',
    Full: 'text-bg-danger',
    Completed: 'text-bg-secondary'
  }[status] || 'text-bg-secondary'
}

function formatDateTime(value) {
  if (!value) return '-'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function loadData() {
  loading.value = true
  error.value = ''
  try {
    const [examData, courseData] = await Promise.all([
      apiRequest('/student/examinations'),
      apiRequest('/student/courses')
    ])
    examinations.value = examData.examinations || []
    courses.value = courseData.courses || []
  } catch (err) {
    error.value = err.message || 'Could not load examinations.'
  } finally {
    loading.value = false
  }
}

async function openSlots(exam) {
  selectedExam.value = exam
  slots.value = []
  modalError.value = ''
  slotsLoading.value = true
  try {
    const data = await apiRequest(`/student/examinations/${exam.id}/slots`)
    if (data.examination) {
      selectedExam.value = { ...exam, ...data.examination }
    }
    slots.value = data.slots || []
  } catch (err) {
    modalError.value = err.message || 'Could not load slots.'
  } finally {
    slotsLoading.value = false
  }
}

function closeModal() {
  if (!bookingBusy.value) {
    selectedExam.value = null
  }
}

async function bookSlot(slot) {
  if (!window.confirm(`Book slot on ${slot.date} (${slot.start_time}–${slot.end_time})?`)) return

  bookingBusy.value = true
  bookingSlotId.value = slot.id
  modalError.value = ''
  message.value = ''

  try {
    const result = await apiRequest('/student/bookings', {
      method: 'POST',
      body: JSON.stringify({ slot_id: slot.id })
    })
    message.value = result.message || 'Examination slot booked successfully.'
    await loadData()
    await openSlots(selectedExam.value)
  } catch (err) {
    modalError.value = err.message || 'Could not book slot.'
  } finally {
    bookingBusy.value = false
    bookingSlotId.value = null
  }
}

onMounted(loadData)
</script>

<style scoped>
.search-input {
  max-width: 280px;
}
.filter-select {
  max-width: 210px;
}
</style>
