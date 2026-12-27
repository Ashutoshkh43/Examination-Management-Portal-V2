
<template>
    <div class="container-fluid p-3">

        <!-- Breadcrumb and Heading -->
        <div class="mb-3">
            <div class="text-secondary small mb-1">
                Home / admin / Dashboard
            </div>
            <!-- Error Message -->
        <div v-if="error" class="alert alert-danger mt-3 mb-0">
            {{ error }}
        </div>
            <h6 class="fw-bold mb-0">Dashboard</h6>
            <div class="d-flex flex-wrap gap-2 mt-3">
                <RouterLink class="btn btn-outline-primary btn-sm" to="/admin/slots">Manage slots</RouterLink>
                <RouterLink class="btn btn-outline-primary btn-sm" to="/admin/bookings">Manage bookings</RouterLink>
                <RouterLink class="btn btn-outline-primary btn-sm" to="/admin/rubrics">Manage rubrics</RouterLink>
                <button
                    class="btn btn-primary btn-sm"
                    :disabled="sendingReminders"
                    @click="sendReminderNotifications"
                >
                    {{ sendingReminders ? 'Sending Notifications...' : 'Send Notification' }}
                </button>
            </div>
            <div v-if="reminderMessage" class="alert alert-info py-2 mt-2 mb-0 small">
                {{ reminderMessage }}
            </div>
        </div>

        <!-- Summary Cards -->
        <div class="row g-3 mb-3">

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Courses</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_courses ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Examinations</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_examinations ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Students</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_students ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Examiners</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_examiners ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Slots</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_slots ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Total Bookings</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_bookings ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4 col-xl-2">
                <div class="card h-100">
                    <div class="card-body py-3">
                        <div class="small">Rubric Criteria</div>
                        <h3 class="fw-bold mb-0">
                            {{ dashboard.total_rubrics ?? 0 }}
                        </h3>
                    </div>
                </div>
            </div>

        </div>

        <!-- Recent Activities -->
        <div class="card mb-3">
            <div class="card-body">

                <h6 class="fw-bold mb-2">Recent Activities</h6>

                <div class="table-responsive">
                    <table class="table table-sm align-middle mb-0">

                        <thead class="table-light">
                            <tr>
                                <th>Date</th>
                                <th>Activity</th>
                                <th>Performed By</th>
                            </tr>
                        </thead>

                        <tbody>
                            <tr
                                v-for="(activity, index) in recentActivities"
                                :key="activity.id || index"
                            >
                                <td>{{ activity.date }}</td>
                                <td>{{ activity.activity }}</td>
                                <td>{{ activity.performed_by }}</td>
                            </tr>

                            <tr v-if="recentActivities.length === 0">
                                <td
                                    colspan="3"
                                    class="text-center text-secondary py-3"
                                >
                                    No recent activities available.
                                </td>
                            </tr>
                        </tbody>

                    </table>
                </div>

            </div>
        </div>

        <!-- Dashboard Charts -->
        <div class="row g-3">

            <!-- Examination Status -->
            <div class="col-12 col-lg-6">
                <div class="card h-100">
                    <div class="card-body">

                        <h6 class="fw-bold mb-3">
                            Examinations by Status
                        </h6>

                        <div
                            v-for="item in examinationStatuses"
                            :key="item.status"
                            class="mb-3"
                        >
                            <div class="d-flex justify-content-between small mb-1">
                                <span>{{ item.status }}</span>
                                <span>{{ item.count }}</span>
                            </div>

                            <div class="progress">
                                <div
                                    class="progress-bar"
                                    role="progressbar"
                                    :style="{ width: getExamWidth(item.count) }"
                                ></div>
                            </div>
                        </div>

                        <p
                            v-if="examinationStatuses.length === 0"
                            class="text-secondary small mb-0"
                        >
                            No examination data available.
                        </p>

                    </div>
                </div>
            </div>

            <!-- Booking Status -->
            <div class="col-12 col-lg-6">
                <div class="card h-100">
                    <div class="card-body">

                        <h6 class="fw-bold mb-3">
                            Bookings by Status
                        </h6>

                        <div
                            v-for="item in bookingStatuses"
                            :key="item.status"
                            class="mb-3"
                        >
                            <div class="d-flex justify-content-between small mb-1">
                                <span>{{ item.status }}</span>
                                <span>{{ item.count }}</span>
                            </div>

                            <div class="progress">
                                <div
                                    class="progress-bar bg-success"
                                    role="progressbar"
                                    :style="{ width: getBookingWidth(item.count) }"
                                ></div>
                            </div>
                        </div>

                        <p
                            v-if="bookingStatuses.length === 0"
                            class="text-secondary small mb-0"
                        >
                            No booking data available.
                        </p>

                    </div>
                </div>
            </div>

        </div>

        

    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { apiRequest } from '../../services/api'

const dashboard = ref({})
const recentActivities = ref([])
const examinationStatuses = ref([])
const bookingStatuses = ref([])
const error = ref('')
const sendingReminders = ref(false)
const reminderMessage = ref('')

function getExamWidth(count) {
    const total = examinationStatuses.value.reduce(
        (sum, item) => sum + item.count,
        0
    )

    return total ? `${(count / total) * 100}%` : '0%'
}

function getBookingWidth(count) {
    const total = bookingStatuses.value.reduce(
        (sum, item) => sum + item.count,
        0
    )

    return total ? `${(count / total) * 100}%` : '0%'
}

function loadDashboard() {
    apiRequest('/admin/dashboard')
        .then((data) => {
            dashboard.value = data
            recentActivities.value = data.recent_activities || []
            examinationStatuses.value = data.examination_statuses || []
            bookingStatuses.value = data.booking_statuses || []
        })
        .catch((err) => {
            error.value = err.message || 'Unable to load dashboard data.'
        })
}

function pollReminderStatus(taskId) {
    let attempts = 0
    const maxAttempts = 10
    const timer = setInterval(async () => {
        attempts += 1
        try {
            const status = await apiRequest(`/admin/reminders/status/${taskId}`)
            if (status.state === 'SUCCESS') {
                clearInterval(timer)
                sendingReminders.value = false
                const r = status.result || {}
                reminderMessage.value = `Reminders complete (${r.reminder_date || 'tomorrow'}): ${r.sent ?? 0} sent, ${r.skipped ?? 0} skipped, ${r.failed ?? 0} failed.`
            } else if (status.state === 'FAILURE') {
                clearInterval(timer)
                sendingReminders.value = false
                error.value = status.error || 'Reminder job failed.'
                reminderMessage.value = ''
            } else if (attempts >= maxAttempts) {
                clearInterval(timer)
                sendingReminders.value = false
                error.value = 'Reminder job timed out. Check that Redis and the Celery worker are running.'
                reminderMessage.value = ''
            }
        } catch (err) {
            clearInterval(timer)
            sendingReminders.value = false
            error.value = err.message || 'Unable to check reminder status.'
            reminderMessage.value = ''
        }
    }, 1500)
}

async function sendReminderNotifications() {
    error.value = ''
    reminderMessage.value = 'Starting reminder notification job...'
    sendingReminders.value = true
    try {
        const data = await apiRequest('/admin/reminders/send', { method: 'POST' })
        pollReminderStatus(data.task_id)
    } catch (err) {
        sendingReminders.value = false
        reminderMessage.value = ''
        error.value = err.message || 'Unable to start reminder job.'
    }
}

onMounted(() => {
    loadDashboard()
})
</script>
