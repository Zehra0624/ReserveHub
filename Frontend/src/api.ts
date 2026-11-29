export type User = {
  id: number
  name: string
  email: string
  role: 'customer' | 'admin'
  is_active: boolean
  created_at?: string
}

export type Room = {
  id: number
  room_name: string
  room_number: string
  room_type: string
  location: string
  capacity: number
  description: string | null
  equipment: string | null
  opening_time: string
  closing_time: string
  status: 'active' | 'inactive'
}

export type Reservation = {
  id: number
  user_id: number
  room_id: number
  reservation_date: string
  start_time: string
  end_time: string
  attendees: number
  purpose: string
  status: 'Pending' | 'Confirmed' | 'Rejected' | 'Cancelled' | 'Completed'
  user?: { id: number; name: string; email: string } | null
  room?: {
    id: number
    room_name: string
    room_number: string
    room_type: string
    location: string
  } | null
}

export type AdminStatistics = {
  total_rooms: number
  active_rooms: number
  total_customers: number
  total_reservations: number
  pending_reservations: number
  confirmed_reservations: number
  cancelled_reservations: number
  completed_reservations: number
}

const TOKEN_KEY = 'reservehub_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export class ApiError extends Error {
  status: number
  errorCode: string

  constructor(message: string, status: number, errorCode = 'API_ERROR') {
    super(message)
    this.status = status
    this.errorCode = errorCode
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> | undefined),
  }
  if (options.body && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json'
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const res = await fetch(path, { ...options, headers })
  const payload = await res.json().catch(() => ({
    success: false,
    message: `Request failed with status ${res.status}`,
    error_code: 'INVALID_RESPONSE',
  }))

  if (!res.ok || payload.success === false) {
    throw new ApiError(
      payload.message || 'Request failed',
      res.status,
      payload.error_code || 'API_ERROR',
    )
  }

  return payload.data as T
}

export const api = {
  // Auth
  async register(name: string, email: string, password: string) {
    return request<{ user: User }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password }),
    })
  },
  async login(email: string, password: string) {
    return request<{ access_token: string; user: User }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },
  async getMe() {
    return request<{ user: User }>('/api/auth/me')
  },
  async logout() {
    return request<void>('/api/auth/logout', { method: 'POST' })
  },

  // Rooms
  async getRooms(params: Record<string, string> = {}) {
    const qs = new URLSearchParams({ per_page: '100', ...params }).toString()
    return request<{ rooms: Room[]; pagination: Record<string, number> }>(`/api/rooms?${qs}`)
  },
  async checkAvailability(roomId: number, date: string, startTime?: string, endTime?: string) {
    const query = new URLSearchParams({ date })
    if (startTime && endTime) {
      query.set('start_time', startTime)
      query.set('end_time', endTime)
    }
    return request<{
      room: Room
      date: string
      room_active: boolean
      reserved_slots: { reservation_id: number; start_time: string; end_time: string; status: string }[]
      requested_slot?: { start_time: string; end_time: string; is_available: boolean; reason: string | null }
    }>(`/api/rooms/${roomId}/availability?${query.toString()}`)
  },
  async createRoom(payload: {
    room_name: string
    room_number: string
    room_type: string
    location: string
    capacity: number
    description?: string
    equipment?: string
    opening_time: string
    closing_time: string
  }) {
    return request<{ room: Room }>('/api/rooms', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
  },
  async setRoomStatus(roomId: number, status: 'active' | 'inactive') {
    return request<{ room: Room }>(`/api/rooms/${roomId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    })
  },
  async deleteRoom(roomId: number) {
    return request<void>(`/api/rooms/${roomId}`, { method: 'DELETE' })
  },

  // Reservations
  async createReservation(payload: {
    room_id: number
    reservation_date: string
    start_time: string
    end_time: string
    attendees: number
    purpose: string
  }) {
    return request<{ reservation_id: number; status: Reservation['status']; reservation: Reservation }>(
      '/api/reservations',
      {
        method: 'POST',
        body: JSON.stringify(payload),
      },
    )
  },
  async getMyReservations(status?: string) {
    const query = new URLSearchParams({ per_page: '100' })
    if (status && status !== 'All') query.set('status', status)
    return request<{ reservations: Reservation[] }>(`/api/reservations?${query.toString()}`)
  },
  async cancelReservation(reservationId: number, remarks?: string) {
    return request<{ reservation_id: number; status: Reservation['status']; reservation: Reservation }>(
      `/api/reservations/${reservationId}/cancel`,
      {
        method: 'PATCH',
        body: JSON.stringify(remarks ? { remarks } : {}),
      },
    )
  },

  // Admin
  async adminGetStatistics() {
    return request<AdminStatistics>('/api/admin/statistics')
  },
  async adminGetReservations(status?: string) {
    const query = new URLSearchParams({ per_page: '100' })
    if (status && status !== 'All') query.set('status', status)
    return request<{ reservations: Reservation[] }>(`/api/admin/reservations?${query.toString()}`)
  },
  async adminUpdateReservationStatus(
    reservationId: number,
    status: 'Confirmed' | 'Rejected' | 'Cancelled' | 'Completed',
    remarks?: string,
  ) {
    return request<{ reservation_id: number; status: Reservation['status']; reservation: Reservation }>(
      `/api/admin/reservations/${reservationId}/status`,
      {
        method: 'PATCH',
        body: JSON.stringify({ status, remarks }),
      },
    )
  },
  async adminGetUsers() {
    return request<{ users: User[] }>('/api/admin/users?per_page=100')
  },
  async adminUpdateUserStatus(userId: number, is_active: boolean) {
    return request<{ user: User }>(`/api/admin/users/${userId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active }),
    })
  },
}
