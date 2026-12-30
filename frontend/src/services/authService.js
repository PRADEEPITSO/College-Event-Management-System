import api from './api';

export const authService = {
  adminLogin: (email, password) => api.post('/auth/admin/login', { email, password }).then((r) => r.data),
  studentLogin: (email, password) => api.post('/auth/student/login', { email, password }).then((r) => r.data),
  studentRegister: (payload) => api.post('/auth/student/register', payload).then((r) => r.data),
  me: () => api.get('/auth/me').then((r) => r.data),
};

export const publicService = {
  getDepartments: () => api.get('/departments').then((r) => r.data),
  getCategories: () => api.get('/categories').then((r) => r.data),
  getEvents: (params) => api.get('/events', { params }).then((r) => r.data),
  getEvent: (id) => api.get(`/events/${id}`).then((r) => r.data),
};

export const studentService = {
  getProfile: () => api.get('/student/profile').then((r) => r.data),
  updateProfile: (payload) => api.put('/student/profile', payload).then((r) => r.data),
  getRegistrations: (params) => api.get('/student/registrations', { params }).then((r) => r.data),
  register: (eventId) => api.post(`/student/events/${eventId}/register`).then((r) => r.data),
  cancel: (registrationId) => api.post(`/student/registrations/${registrationId}/cancel`).then((r) => r.data),
  submitFeedback: (eventId, payload) => api.post(`/student/events/${eventId}/feedback`, payload).then((r) => r.data),
};

export const adminService = {
  getStats: () => api.get('/admin/dashboard/stats').then((r) => r.data),
  getStudents: (params) => api.get('/admin/students', { params }).then((r) => r.data),
  getStudent: (id) => api.get(`/admin/students/${id}`).then((r) => r.data),
  createStudent: (payload) => api.post('/admin/students', payload).then((r) => r.data),
  updateStudent: (id, payload) => api.put(`/admin/students/${id}`, payload).then((r) => r.data),
  deleteStudent: (id) => api.delete(`/admin/students/${id}`).then((r) => r.data),
  getEvents: (params) => api.get('/admin/events', { params }).then((r) => r.data),
  getEvent: (id) => api.get(`/admin/events/${id}`).then((r) => r.data),
  createEvent: (payload) => api.post('/admin/events', payload).then((r) => r.data),
  updateEvent: (id, payload) => api.put(`/admin/events/${id}`, payload).then((r) => r.data),
  deleteEvent: (id) => api.delete(`/admin/events/${id}`).then((r) => r.data),
  togglePublish: (id, is_published) => api.patch(`/admin/events/${id}/publish`, { is_published }).then((r) => r.data),
  getCategories: () => api.get('/admin/categories').then((r) => r.data),
  createCategory: (payload) => api.post('/admin/categories', payload).then((r) => r.data),
  updateCategory: (id, payload) => api.put(`/admin/categories/${id}`, payload).then((r) => r.data),
  deleteCategory: (id) => api.delete(`/admin/categories/${id}`).then((r) => r.data),
  getRegistrations: (params) => api.get('/admin/registrations', { params }).then((r) => r.data),
  updateRegistration: (id, payload) => api.put(`/admin/registrations/${id}`, payload).then((r) => r.data),
  deleteRegistration: (id) => api.delete(`/admin/registrations/${id}`).then((r) => r.data),
  getAttendance: (params) => api.get('/admin/attendance', { params }).then((r) => r.data),
  markAttendance: (payload) => api.post('/admin/attendance/mark', payload).then((r) => r.data),
  bulkAttendance: (payload) => api.post('/admin/attendance/bulk', payload).then((r) => r.data),
  getReportSummary: () => api.get('/admin/reports/summary').then((r) => r.data),
  getProfile: () => api.get('/admin/profile').then((r) => r.data),
  updateProfile: (payload) => api.put('/admin/profile', payload).then((r) => r.data),
};
