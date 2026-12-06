
<template>
  <div class="container-fluid py-4">

    <div class="mb-4">
      <h2 class="fw-bold mb-1">My Profile</h2>
      <p class="text-muted mb-0">
        View and manage your personal information and registered courses.
      </p>
    </div>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-primary"></div>
      <p class="text-muted mt-2">Loading your profile...</p>
    </div>

    <template v-else>

      <div v-if="error" class="alert alert-danger">
        {{ error }}
      </div>

      <div v-if="message" class="alert alert-success">
        {{ message }}
      </div>

      <form v-if="!error || form.fullname" @submit.prevent="saveProfile">

        <!-- Personal Information -->
        <div class="card shadow-sm border-0 mb-4">
          <div class="card-header bg-white py-3">
            <h5 class="fw-bold mb-0">Personal Information</h5>
          </div>

          <div class="card-body">
            <div class="row g-3">

              <div class="col-md-6">
                <label class="form-label">Full Name</label>
                <input
                  v-model="form.fullname"
                  type="text"
                  class="form-control"
                  required
                >
              </div>

              <div class="col-md-6">
                <label class="form-label">Email Address</label>
                <input
                  :value="form.email"
                  type="email"
                  class="form-control"
                  disabled
                >
              </div>

              <div class="col-md-6">
                <label class="form-label">Registration Number</label>
                <input
                  :value="form.registration_number"
                  type="text"
                  class="form-control"
                  disabled
                >
              </div>

              <div class="col-md-6">
                <label class="form-label">Department</label>
                <input
                  v-model="form.department"
                  type="text"
                  class="form-control"
                  placeholder="Enter your department"
                >
              </div>

              <div class="col-md-6">
                <label class="form-label">Semester</label>
                <select
                  v-model="form.semester"
                  class="form-select"
                >
                  <option value="">Select semester</option>
                  <option
                    v-for="number in 8"
                    :key="number"
                    :value="String(number)"
                  >
                    Semester {{ number }}
                  </option>
                </select>
              </div>

              <div class="col-md-6">
                <label class="form-label">Contact Number</label>
                <input
                  v-model="form.contact"
                  type="tel"
                  class="form-control"
                  placeholder="Enter contact number"
                >
              </div>

            </div>
          </div>
        </div>

        <!-- Course Selection -->
        <div class="card shadow-sm border-0 mb-4">
          <div class="card-header bg-white py-3">
            <div>
              <h5 class="fw-bold mb-1">My Registered Courses</h5>
              <p class="text-muted small mb-0">
                Select the courses you are pursuing in your current semester.
              </p>
            </div>
          </div>

          <div class="card-body">

            <div v-if="coursesLoading" class="text-center py-3">
              <div class="spinner-border spinner-border-sm text-primary"></div>
              <span class="ms-2 text-muted">Loading courses...</span>
            </div>

            <div v-else-if="courses.length === 0" class="alert alert-warning mb-0">
              No active courses are available. Please contact the Admin.
            </div>

            <div v-else class="row g-3">

              <div
                v-for="course in courses"
                :key="course.id"
                class="col-md-6 col-lg-4"
              >
                <label
                  class="course-option d-flex align-items-start gap-3 p-3 rounded"
                  :class="form.courses.includes(course.course_code)
                    ? 'course-selected'
                    : ''"
                >
                  <input
                    v-model="form.courses"
                    type="checkbox"
                    class="form-check-input mt-1"
                    :value="course.course_code"
                  >

                  <span>
                    <strong class="d-block">
                      {{ course.course_code }}
                    </strong>
                    <span class="text-muted small">
                      {{ course.course_name }}
                    </span>
                  </span>
                </label>
              </div>

            </div>

            <div class="mt-4">
              <strong>Selected courses: </strong>
              <span class="text-muted">
                {{ form.courses.length }} course(s)
              </span>
            </div>

            <div v-if="form.courses.length" class="d-flex flex-wrap gap-2 mt-2">
              <span
                v-for="code in form.courses"
                :key="code"
                class="badge text-bg-primary"
              >
                {{ code }}
              </span>
            </div>

          </div>
        </div>

        <!-- Save -->
        <div class="d-flex justify-content-end gap-2">
          <button
            type="button"
            class="btn btn-outline-secondary"
            :disabled="saving"
            @click="loadProfile"
          >
            Reset
          </button>

          <button
            type="submit"
            class="btn btn-primary px-4"
            :disabled="saving"
          >
            {{ saving ? 'Saving...' : 'Save Profile' }}
          </button>
        </div>

      </form>

    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { apiRequest } from '../../services/api.js'

const loading = ref(true)
const coursesLoading = ref(true)
const saving = ref(false)

const error = ref('')
const message = ref('')

const courses = ref([])

const emptyForm = () => ({
  fullname: '',
  email: '',
  registration_number: '',
  department: '',
  semester: '',
  contact: '',
  courses: []
})

const form = ref(emptyForm())

async function loadProfile() {
  loading.value = true
  coursesLoading.value = true
  error.value = ''
  message.value = ''

  try {
    const [profileData, courseData] = await Promise.all([
      apiRequest('/student/profile'),
      apiRequest('/student/courses')
    ])

    const profile = profileData.profile

    form.value = {
      fullname: profile.fullname || '',
      email: profile.email || '',
      registration_number: profile.registration_number || '',
      department: profile.department || '',
      semester: profile.semester || '',
      contact: profile.contact || '',
      courses: profile.courses || []
    }

    courses.value = courseData.courses || []

  } catch (err) {
    error.value = err.message || 'Unable to load student profile.'
  } finally {
    loading.value = false
    coursesLoading.value = false
  }
}

async function saveProfile() {
  saving.value = true
  error.value = ''
  message.value = ''

  try {
    const payload = {
      fullname: form.value.fullname,
      department: form.value.department,
      semester: form.value.semester,
      contact: form.value.contact,
      courses: form.value.courses
    }

    const result = await apiRequest('/student/profile', {
      method: 'PUT',
      body: JSON.stringify(payload)
    })

    message.value = result.message || 'Profile updated successfully.'

    if (result.profile) {
      form.value = {
        ...form.value,
        ...result.profile
      }
    }

  } catch (err) {
    error.value = err.message || 'Unable to update student profile.'
  } finally {
    saving.value = false
  }
}

onMounted(loadProfile)
</script>

<style scoped>
.course-option {
  height: 100%;
  border: 1px solid #dee2e6;
  cursor: pointer;
  transition: background-color 0.2s, border-color 0.2s;
}

.course-option:hover {
  border-color: #0d6efd;
  background-color: #f8faff;
}

.course-selected {
  border-color: #0d6efd;
  background-color: #eef5ff;
}

.course-option .form-check-input {
  flex-shrink: 0;
}
</style>
