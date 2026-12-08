<template>
  <div class="container-fluid py-4">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
      <div>
        <h2 class="fw-bold mb-1">My Profile</h2>
        <p class="text-muted mb-0">View and update your personal information.</p>
      </div>
      <button
        v-if="profile && !editing"
        class="btn btn-primary"
        @click="beginEdit"
      >
        Edit Profile
      </button>
    </div>

    <div v-if="loading" class="text-center py-5">
      <div class="spinner-border text-primary"></div>
      <p class="text-muted mt-2">Loading your profile...</p>
    </div>

    <div v-else>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div v-if="message" class="alert alert-success">{{ message }}</div>

      <section v-if="profile && !editing" class="card border-0 shadow-sm">
        <div class="card-header bg-white py-3">
          <h5 class="fw-bold mb-0">Saved Profile</h5>
        </div>
        <div class="card-body">
          <div class="row g-4">
            <div class="col-md-6">
              <div class="text-muted small">Full Name</div>
              <div class="fw-semibold">{{ profile.fullname }}</div>
            </div>
            <div class="col-md-6">
              <div class="text-muted small">Email Address</div>
              <div class="fw-semibold">{{ profile.email }}</div>
            </div>
            <div class="col-md-6">
              <div class="text-muted small">Registration Number</div>
              <div class="fw-semibold">{{ profile.registration_number || '—' }}</div>
            </div>
            <div class="col-md-6">
              <div class="text-muted small">Department</div>
              <div class="fw-semibold">{{ profile.department || '—' }}</div>
            </div>
            <div class="col-md-6">
              <div class="text-muted small">Semester</div>
              <div class="fw-semibold">{{ profile.semester || 'Not assigned' }}</div>
            </div>
            <div class="col-md-6">
              <div class="text-muted small">Contact Number</div>
              <div class="fw-semibold">{{ profile.contact || '—' }}</div>
            </div>
            <div class="col-12">
              <div class="text-muted small mb-2">Registered Courses</div>
              <div v-if="profile.courses.length" class="d-flex flex-wrap gap-2">
                <span
                  v-for="course in profile.courses"
                  :key="course"
                  class="badge text-bg-primary"
                >
                  {{ course }}
                </span>
              </div>
              <span v-else class="text-muted">No courses selected.</span>
            </div>
          </div>
        </div>
      </section>

      <form v-else-if="profile && editing" @submit.prevent="saveProfile">
        <section class="card border-0 shadow-sm mb-4">
          <div class="card-header bg-white py-3">
            <h5 class="fw-bold mb-0">Edit Personal Information</h5>
          </div>
          <div class="card-body">
            <div class="row g-3">
              <div class="col-md-6">
                <label class="form-label">Full Name</label>
                <input v-model.trim="form.fullname" class="form-control" required>
              </div>
              <div class="col-md-6">
                <label class="form-label">Email Address</label>
                <input :value="profile.email" class="form-control" disabled>
              </div>
              <div class="col-md-6">
                <label class="form-label">Registration Number</label>
                <input :value="profile.registration_number" class="form-control" disabled>
              </div>
              <div class="col-md-6">
                <label class="form-label">Department</label>
                <input v-model.trim="form.department" class="form-control">
              </div>
              <div class="col-md-6">
                <label class="form-label">Semester</label>
                <input :value="profile.semester || 'Not assigned'" class="form-control" disabled>
                <div class="form-text">Contact the administrator to change your semester.</div>
              </div>
              <div class="col-md-6">
                <label class="form-label">Contact Number</label>
                <input v-model.trim="form.contact" type="tel" class="form-control">
              </div>
            </div>
          </div>
        </section>

        <section class="card border-0 shadow-sm mb-4">
          <div class="card-header bg-white py-3">
            <h5 class="fw-bold mb-1">Registered Courses</h5>
            <p class="text-muted small mb-0">Choose up to four courses for this semester.</p>
          </div>
          <div class="card-body">
            <div v-if="courses.length" class="row g-3">
              <div
                v-for="course in courses"
                :key="course.id"
                class="col-md-6 col-lg-4"
              >
                <label class="course-option d-flex align-items-start gap-3 p-3 rounded">
                  <input
                    v-model="form.courses"
                    type="checkbox"
                    class="form-check-input mt-1"
                    :value="course.course_code"
                    :disabled="!form.courses.includes(course.course_code) && form.courses.length >= 4"
                  >
                  <span>
                    <strong class="d-block">{{ course.course_code }}</strong>
                    <span class="text-muted small">{{ course.course_name }}</span>
                  </span>
                </label>
              </div>
            </div>
            <div v-else class="alert alert-warning mb-0">
              No active courses are available. Please contact the administrator.
            </div>
            <div class="mt-3 text-muted">
              Selected courses: {{ form.courses.length }} / 4
            </div>
          </div>
        </section>

        <div class="d-flex justify-content-end gap-2">
          <button
            type="button"
            class="btn btn-outline-secondary"
            :disabled="saving"
            @click="cancelEdit"
          >
            Cancel
          </button>
          <button type="submit" class="btn btn-primary" :disabled="saving">
            {{ saving ? 'Saving...' : 'Save Profile' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../../services/api.js'

const loading = ref(true)
const saving = ref(false)
const editing = ref(false)
const error = ref('')
const message = ref('')
const profile = ref(null)
const courses = ref([])
const form = ref({
  fullname: '',
  department: '',
  contact: '',
  courses: []
})

function copyProfile(source) {
  return {
    fullname: source.fullname || '',
    department: source.department || '',
    contact: source.contact || '',
    courses: [...(source.courses || [])]
  }
}

async function loadProfile() {
  loading.value = true
  error.value = ''
  try {
    const [profileData, courseData] = await Promise.all([
      apiRequest('/student/profile'),
      apiRequest('/student/courses')
    ])
    profile.value = profileData.profile
    courses.value = courseData.courses || []
    form.value = copyProfile(profile.value)
  } catch (err) {
    error.value = err.message || 'Unable to load your profile.'
  } finally {
    loading.value = false
  }
}

function beginEdit() {
  form.value = copyProfile(profile.value)
  message.value = ''
  error.value = ''
  editing.value = true
}

function cancelEdit() {
  form.value = copyProfile(profile.value)
  error.value = ''
  editing.value = false
}

async function saveProfile() {
  saving.value = true
  error.value = ''
  message.value = ''
  try {
    const result = await apiRequest('/student/profile', {
      method: 'PUT',
      body: JSON.stringify(form.value)
    })
    profile.value = { ...profile.value, ...result.profile }
    form.value = copyProfile(profile.value)
    editing.value = false
    message.value = result.message || 'Profile updated successfully.'
  } catch (err) {
    error.value = err.message || 'Unable to update your profile.'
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
}

.course-option:hover {
  border-color: #0d6efd;
  background: #f8faff;
}
</style>