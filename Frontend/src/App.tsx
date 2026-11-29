import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  api,
  ApiError,
  getStoredToken,
  setStoredToken,
  type AdminStatistics,
  type Reservation,
  type Room,
  type User,
} from './api'

type Page = 'dashboard' | 'explore' | 'bookings' | 'room' | 'confirmation' | 'admin' | 'login'

const ROOM_COLORS = ['pink', 'orange', 'teal', 'blue', 'yellow']
const ROOM_CROPS = ['50% 44%', '18% 56%', '83% 50%', '66% 48%', '34% 38%', '92% 45%']
const ROOM_TYPES = ['Meeting Room', 'Conference Room', 'Study Room', 'Computer Lab', 'Seminar Hall']

function roomColor(index: number) {
  return ROOM_COLORS[index % ROOM_COLORS.length]
}

function roomCrop(index: number) {
  return ROOM_CROPS[index % ROOM_CROPS.length]
}

function futureDateString(daysAhead = 1) {
  const d = new Date()
  d.setDate(d.getDate() + daysAhead)
  return d.toISOString().slice(0, 10)
}

function initials(name?: string) {
  if (!name) return '?'
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
}

function Icon({ name, size = 20 }: { name: string; size?: number }) {
  const paths: Record<string, React.ReactNode> = {
    home: (
      <>
        <path d="M3 11 12 3l9 8" />
        <path d="M5 10v10h14V10M9 20v-6h6v6" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-4-4" />
      </>
    ),
    calendar: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M16 3v4M8 3v4M3 10h18" />
      </>
    ),
    user: (
      <>
        <circle cx="12" cy="8" r="4" />
        <path d="M4 21c.7-5 3.3-7 8-7s7.3 2 8 7" />
      </>
    ),
    arrow: <path d="M5 12h14m-5-5 5 5-5 5" />,
    users: (
      <>
        <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
        <circle cx="9" cy="7" r="4" />
        <path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8" />
      </>
    ),
    pin: (
      <>
        <path d="M20 10c0 5-8 11-8 11S4 15 4 10a8 8 0 1 1 16 0Z" />
        <circle cx="12" cy="10" r="2.5" />
      </>
    ),
    clock: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v6l4 2" />
      </>
    ),
    chevron: <path d="m9 18 6-6-6-6" />,
    logout: <path d="M10 17l5-5-5-5M15 12H3M21 20V4a2 2 0 0 0-2-2h-6" />,
    plus: <path d="M12 5v14M5 12h14" />,
    menu: <path d="M4 7h16M4 12h16M4 17h16" />,
    star: <path d="m12 2 2.6 6.7L22 9l-5.7 4.7 2 7.3-6.3-4-6.3 4 2-7.3L2 9l7.4-.3Z" />,
    building: <path d="M4 21V4h11v17M15 9h5v12M8 8h3M8 12h3M8 16h3M2 21h20" />,
  }
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.25"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  )
}

function Logo({ compact = false, onClick }: { compact?: boolean; onClick?: () => void }) {
  return (
    <button
      className={`logo ${compact ? 'compact' : ''}`}
      onClick={onClick ?? (() => location.reload())}
      aria-label="ReserveHub home"
    >
      <span className="logo-mark">R</span>
      <span>
        RESERVE<span className="logo-pop">HUB</span>
      </span>
    </button>
  )
}

function Button({
  children,
  onClick,
  variant = 'orange',
  type = 'button',
  disabled = false,
}: {
  children: React.ReactNode
  onClick?: () => void
  variant?: string
  type?: 'button' | 'submit'
  disabled?: boolean
}) {
  return (
    <button type={type} className={`btn ${variant}`} onClick={onClick} disabled={disabled}>
      {children}
    </button>
  )
}

function Badge({ children, tone = 'teal' }: { children: React.ReactNode; tone?: string }) {
  return <span className={`badge ${tone}`}>{children}</span>
}

function Sticker({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return <span className={`sticker ${className}`}>{children}</span>
}

function Header({
  page,
  setPage,
  user,
  onLogout,
}: {
  page: Page
  setPage: (page: Page) => void
  user: User | null
  onLogout: () => void
}) {
  const [open, setOpen] = useState(false)
  const links: [Page, string][] = [
    ['dashboard', 'Dashboard'],
    ['explore', 'Explore Rooms'],
    ['bookings', 'My Bookings'],
  ]
  return (
    <header className="topbar">
      <Logo onClick={() => setPage('dashboard')} />
      <nav className={open ? 'open' : ''}>
        {links.map(([key, label]) => (
          <button
            key={key}
            className={page === key || (key === 'explore' && page === 'room') ? 'active' : ''}
            onClick={() => {
              setPage(key)
              setOpen(false)
            }}
          >
            {label}
          </button>
        ))}
        {user?.role === 'admin' && (
          <button
            className={page === 'admin' ? 'active' : ''}
            onClick={() => {
              setPage('admin')
              setOpen(false)
            }}
          >
            Admin
          </button>
        )}
      </nav>
      <div className="header-actions">
        <button
          className="icon-button"
          aria-label="My Bookings"
          onClick={() => setPage('bookings')}
          title="My Bookings"
        >
          <Icon name="calendar" />
        </button>
        {user ? (
          <>
            <button className="avatar" title={`${user.name} (${user.role})`}>
              {initials(user.name)}
            </button>
            <button
              className="icon-button"
              onClick={onLogout}
              aria-label="Log out"
              title="Log out"
            >
              <Icon name="logout" size={18} />
            </button>
          </>
        ) : (
          <Button variant="white" onClick={() => setPage('login')}>
            LOGIN
          </Button>
        )}
        <button
          className="mobile-menu"
          onClick={() => setOpen(!open)}
          aria-label="Toggle navigation"
        >
          <Icon name="menu" />
        </button>
      </div>
    </header>
  )
}

function Dashboard({
  setPage,
  user,
  rooms,
  reservations,
}: {
  setPage: (page: Page) => void
  user: User | null
  rooms: Room[]
  reservations: Reservation[]
}) {
  const activeRoomsCount = rooms.filter((r) => r.status === 'active').length
  const totalCount = reservations.length
  const upcomingCount = reservations.filter(
    (r) => r.status === 'Pending' || r.status === 'Confirmed',
  ).length
  const completedCount = reservations.filter((r) => r.status === 'Completed').length
  const cancelledCount = reservations.filter((r) => r.status === 'Cancelled').length
  const nextReservation = reservations.find(
    (r) => r.status === 'Confirmed' || r.status === 'Pending',
  )

  const formatDay = (iso?: string) => (iso ? iso.slice(8, 10) : '--')
  const formatMonth = (iso?: string) => {
    if (!iso) return '---'
    const d = new Date(`${iso}T00:00:00`)
    return d.toLocaleString('en-US', { month: 'short' }).toUpperCase()
  }

  return (
    <main>
      <section className="hero-grid">
        <div className="hero-copy">
          <Sticker className="blue-sticker">
            {user ? `HELLO, ${user.name.split(' ')[0].toUpperCase()}!` : 'WELCOME TO RESERVEHUB!'}
          </Sticker>
          <h1>
            MAKE ROOM
            <br />
            FOR <span>GREAT</span>
            <br />
            IDEAS!
          </h1>
          <p>
            Book bold spaces for even bolder thinking. Your next brilliant meeting is only a few
            clicks away.
          </p>
          <Button onClick={() => setPage('explore')}>
            BOOK A ROOM <Icon name="arrow" />
          </Button>
          <span className="scribble">No boring meetings allowed ↗</span>
        </div>
        <div className="hero-art">
          <img
            src="/assets/reservehub-team.png"
            alt="Creative team collaborating in a ReserveHub meeting room"
          />
          <Sticker className="burst">
            IDEAS
            <br />
            HAPPEN
            <br />
            HERE!
          </Sticker>
          <Sticker className="mini-ticket">
            <Icon name="calendar" /> {activeRoomsCount} ACTIVE ROOMS
          </Sticker>
        </div>
      </section>

      <section className="stats-row">
        {[
          ['TOTAL BOOKINGS', String(totalCount).padStart(2, '0'), 'orange', 'calendar'],
          ['UPCOMING', String(upcomingCount).padStart(2, '0'), 'pink', 'clock'],
          ['COMPLETED', String(completedCount).padStart(2, '0'), 'teal', 'star'],
          ['CANCELLED', String(cancelledCount).padStart(2, '0'), 'blue', 'logout'],
        ].map(([label, value, color, icon]) => (
          <article className={`stat-card ${color}`} key={label}>
            <div>
              <span>{label}</span>
              <strong>{value}</strong>
            </div>
            <span className="stat-icon">
              <Icon name={icon} size={28} />
            </span>
          </article>
        ))}
      </section>

      <section className="section-block">
        <div className="section-title">
          <div>
            <span className="eyebrow">ON THE AGENDA</span>
            <h2>UP NEXT!</h2>
          </div>
          <button className="text-link" onClick={() => setPage('bookings')}>
            VIEW ALL <Icon name="arrow" />
          </button>
        </div>
        <div className="dashboard-lower">
          {nextReservation ? (
            <article className="upcoming-card">
              <div className="date-tile">
                <strong>{formatDay(nextReservation.reservation_date)}</strong>
                <span>{formatMonth(nextReservation.reservation_date)}</span>
              </div>
              <div className="upcoming-info">
                <Badge tone={nextReservation.status === 'Confirmed' ? 'teal' : 'yellow'}>
                  {nextReservation.status.toUpperCase()}
                </Badge>
                <h3>{nextReservation.room?.room_name ?? `Room #${nextReservation.room_id}`}</h3>
                <p>
                  <Icon name="clock" /> {nextReservation.start_time} — {nextReservation.end_time}{' '}
                  &nbsp; <Icon name="pin" /> {nextReservation.room?.location ?? 'Campus'}
                </p>
              </div>
              <button
                className="round-arrow"
                onClick={() => setPage('bookings')}
                aria-label="View booking"
              >
                <Icon name="chevron" />
              </button>
            </article>
          ) : (
            <article className="upcoming-card">
              <div className="date-tile">
                <strong>--</strong>
                <span>NONE</span>
              </div>
              <div className="upcoming-info">
                <Badge tone="blue">{user ? 'NO UPCOMING' : 'GUEST VIEW'}</Badge>
                <h3>{user ? 'No upcoming reservations yet' : 'Sign in to see your bookings'}</h3>
                <p>Explore {activeRoomsCount} available rooms and reserve your slot.</p>
              </div>
              <button
                className="round-arrow"
                onClick={() => setPage(user ? 'explore' : 'login')}
                aria-label="Explore or Login"
              >
                <Icon name="chevron" />
              </button>
            </article>
          )}
          <article className="quick-card">
            <Sticker>QUICK BOOK</Sticker>
            <h3>
              Need a room
              <br />
              right now?
            </h3>
            <p>{activeRoomsCount} active spaces ready to book.</p>
            <Button variant="black" onClick={() => setPage('explore')}>
              FIND ONE <Icon name="arrow" />
            </Button>
          </article>
        </div>
      </section>
    </main>
  )
}

function RoomCard({
  room,
  index,
  onView,
}: {
  room: Room
  index: number
  onView: () => void
}) {
  const isAvailable = room.status === 'active'
  const tags = (room.equipment || 'WIFI, WHITEBOARD')
    .split(',')
    .map((t) => t.trim().toUpperCase())
    .slice(0, 3)

  return (
    <article className={`room-card ${roomColor(index)}`}>
      <div className="room-image">
        <img
          src="/assets/reservehub-team.png"
          alt={room.room_name}
          style={{ objectPosition: roomCrop(index) }}
        />
        <Badge tone={isAvailable ? 'teal' : 'pink'}>
          {isAvailable ? 'AVAILABLE!' : 'INACTIVE'}
        </Badge>
        <span className="room-number">{room.room_number}</span>
      </div>
      <div className="room-body">
        <span className="room-type">{room.room_type}</span>
        <h3>{room.room_name}</h3>
        <div className="room-meta">
          <span>
            <Icon name="users" /> {room.capacity} people
          </span>
          <span>
            <Icon name="pin" /> {room.location}
          </span>
        </div>
        <div className="facility-list">
          {tags.map((tag) => (
            <span key={tag}>{tag}</span>
          ))}
        </div>
        <Button variant={isAvailable ? 'white' : 'muted'} onClick={onView} disabled={!isAvailable}>
          {isAvailable ? (
            <>
              VIEW ROOM <Icon name="arrow" />
            </>
          ) : (
            'NOT AVAILABLE'
          )}
        </Button>
      </div>
    </article>
  )
}

function Explore({
  setPage,
  setSelected,
}: {
  setPage: (page: Page) => void
  setSelected: (room: Room) => void
}) {
  const [rooms, setRooms] = useState<Room[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [capacity, setCapacity] = useState('')
  const [roomType, setRoomType] = useState('')
  const [sortBy, setSortBy] = useState('recommended')

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    const params: Record<string, string> = {}
    if (search.trim()) params.search = search.trim()
    if (capacity) params.min_capacity = capacity
    if (roomType) params.room_type = roomType

    api
      .getRooms(params)
      .then((data) => {
        if (!cancelled) {
          setRooms(data.rooms)
          setError('')
        }
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load rooms')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [search, capacity, roomType])

  const visible = useMemo(() => {
    const copy = [...rooms]
    if (sortBy === 'capacity') copy.sort((a, b) => b.capacity - a.capacity)
    if (sortBy === 'name') copy.sort((a, b) => a.room_name.localeCompare(b.room_name))
    return copy
  }, [rooms, sortBy])

  return (
    <main>
      <section className="page-intro">
        <Sticker className="pink-sticker">{rooms.length} SPACES. BIG POSSIBILITIES.</Sticker>
        <h1>
          FIND YOUR <span>SPACE!</span>
        </h1>
        <p>From tiny think tanks to all-hands headquarters — your perfect room is waiting.</p>
      </section>
      <section className="filter-panel">
        <label className="search-box">
          <Icon name="search" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search rooms by name, number, or location..."
          />
        </label>
        <label>
          <span>CAPACITY</span>
          <select value={capacity} onChange={(e) => setCapacity(e.target.value)}>
            <option value="">Any capacity</option>
            <option value="6">6+ people</option>
            <option value="12">12+ people</option>
            <option value="20">20+ people</option>
            <option value="40">40+ people</option>
          </select>
        </label>
        <label>
          <span>ROOM TYPE</span>
          <select value={roomType} onChange={(e) => setRoomType(e.target.value)}>
            <option value="">All types</option>
            {ROOM_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span>SORT</span>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            aria-label="Sort rooms"
          >
            <option value="recommended">Recommended</option>
            <option value="capacity">Capacity (High–Low)</option>
            <option value="name">A–Z</option>
          </select>
        </label>
      </section>
      <div className="results-bar">
        <strong>{loading ? 'LOADING...' : `${visible.length} GREAT SPACES`}</strong>
        <span>{error ? error : 'Live rooms from ReserveHub MySQL backend'}</span>
      </div>
      <section className="room-grid">
        {visible.map((room, index) => (
          <RoomCard
            key={room.id}
            room={room}
            index={index}
            onView={() => {
              setSelected(room)
              setPage('room')
            }}
          />
        ))}
      </section>
      {!loading && !visible.length && (
        <div className="empty-state">
          <Sticker>WHOOPS!</Sticker>
          <h2>NO ROOMS FOUND</h2>
          <p>Try widening your search. Great ideas need a little flexibility.</p>
        </div>
      )}
    </main>
  )
}

function RoomDetail({
  room,
  user,
  setPage,
  onBooked,
}: {
  room: Room
  user: User | null
  setPage: (page: Page) => void
  onBooked: (res: Reservation) => void
}) {
  const [date, setDate] = useState(futureDateString(1))
  const [startTime, setStartTime] = useState('10:00')
  const [endTime, setEndTime] = useState('11:00')
  const [attendees, setAttendees] = useState(Math.min(4, room.capacity))
  const [purpose, setPurpose] = useState('')
  const [availabilityMsg, setAvailabilityMsg] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const equipmentList = (room.equipment || 'High-speed WiFi, Whiteboard')
    .split(',')
    .map((e) => e.trim().toUpperCase())

  const handleCheckAvailability = async () => {
    setError('')
    setAvailabilityMsg('')
    try {
      const res = await api.checkAvailability(room.id, date, startTime, endTime)
      if (res.requested_slot?.is_available) {
        setAvailabilityMsg('Slot is available!')
      } else {
        setError(res.requested_slot?.reason || 'Slot is not available.')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to check availability')
    }
  }

  const book = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!user) {
      setPage('login')
      return
    }
    if (attendees > room.capacity) {
      return setError(`This room holds a maximum of ${room.capacity} people.`)
    }
    if (!purpose.trim()) {
      return setError('Please enter a purpose for your reservation.')
    }

    setSubmitting(true)
    try {
      const data = await api.createReservation({
        room_id: room.id,
        reservation_date: date,
        start_time: startTime,
        end_time: endTime,
        attendees,
        purpose: purpose.trim(),
      })
      onBooked(data.reservation)
      setPage('confirmation')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create reservation')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="detail-page">
      <button className="back-link" onClick={() => setPage('explore')}>
        ← BACK TO ALL ROOMS
      </button>
      <section className="detail-grid">
        <div>
          <div className="detail-image pink">
            <img src="/assets/reservehub-team.png" alt={room.room_name} />
            <Sticker className="burst">
              ROOM
              <br />
              TO THINK!
            </Sticker>
          </div>
          <div className="detail-copy">
            <Badge tone={room.status === 'active' ? 'teal' : 'pink'}>
              {room.status === 'active' ? 'ACTIVE ROOM' : 'INACTIVE'}
            </Badge>
            <h1>{room.room_name}</h1>
            <p>
              {room.description ||
                'A bright, flexible studio made for workshops, brainstorms and focused sessions.'}
            </p>
            <div className="detail-facts">
              <span>
                <Icon name="users" />
                <strong>{room.capacity}</strong> CAPACITY
              </span>
              <span>
                <Icon name="pin" />
                <strong>{room.location}</strong> LOCATION
              </span>
              <span>
                <Icon name="clock" />
                <strong>
                  {room.opening_time}–{room.closing_time}
                </strong>{' '}
                HOURS
              </span>
            </div>
            <h3>WHAT&apos;S INSIDE</h3>
            <div className="facility-list large">
              {equipmentList.map((item) => (
                <span key={item}>{item}</span>
              ))}
            </div>
          </div>
        </div>
        <form className="booking-form" onSubmit={book}>
          <Sticker className="yellow-sticker">LET&apos;S MAKE IT HAPPEN!</Sticker>
          <h2>BOOK THIS ROOM</h2>
          <p>
            {user
              ? 'Pick your slot. We’ll submit it to ReserveHub.'
              : 'Sign in first or click Book Now to log in.'}
          </p>
          <div className="form-grid">
            <label className="full">
              <span>RESERVATION DATE</span>
              <input
                type="date"
                value={date}
                onChange={(e) => {
                  setDate(e.target.value)
                  setAvailabilityMsg('')
                }}
                required
              />
            </label>
            <label>
              <span>START TIME</span>
              <input
                type="time"
                value={startTime}
                onChange={(e) => {
                  setStartTime(e.target.value)
                  setAvailabilityMsg('')
                }}
                required
              />
            </label>
            <label>
              <span>END TIME</span>
              <input
                type="time"
                value={endTime}
                onChange={(e) => {
                  setEndTime(e.target.value)
                  setAvailabilityMsg('')
                }}
                required
              />
            </label>
            <label className="full">
              <span>NUMBER OF ATTENDEES</span>
              <input
                type="number"
                min="1"
                max={room.capacity}
                value={attendees}
                onChange={(e) => {
                  setAttendees(Number(e.target.value))
                  setError('')
                }}
                required
              />
            </label>
            <label className="full">
              <span>PURPOSE</span>
              <textarea
                value={purpose}
                onChange={(e) => setPurpose(e.target.value)}
                placeholder="Tell us what brilliant thing you're planning..."
                required
              />
            </label>
          </div>
          {availabilityMsg && (
            <div style={{ marginBottom: 12, fontWeight: 800, color: '#146c5e' }}>
              ✓ {availabilityMsg}
            </div>
          )}
          {error && <div className="form-error">! {error}</div>}
          <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
            <Button variant="white" onClick={handleCheckAvailability}>
              CHECK AVAILABILITY
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'BOOKING...' : 'BOOK NOW'} <Icon name="arrow" />
            </Button>
          </div>
          <small>Room operating hours: {room.opening_time} – {room.closing_time}</small>
        </form>
      </section>
    </main>
  )
}

function Confirmation({
  reservation,
  room,
  setPage,
}: {
  reservation: Reservation | null
  room: Room
  setPage: (page: Page) => void
}) {
  return (
    <main className="confirmation">
      <div className="confetti c1">✦</div>
      <div className="confetti c2">✷</div>
      <div className="confetti c3">✦</div>
      <Sticker className="blue-sticker">NICE CHOICE!</Sticker>
      <h1>
        YOU&apos;RE
        <br />
        <span>BOOKED!</span>
      </h1>
      <p className="confirmation-lead">
        We saved your spot. Time to gather the team and make something happen.
      </p>
      <article className="ticket">
        <div className="ticket-main">
          <Badge tone="yellow">{reservation?.status?.toUpperCase() ?? 'PENDING'}</Badge>
          <span className="ticket-label">ROOM</span>
          <h2>{reservation?.room?.room_name ?? room.room_name}</h2>
          <div className="ticket-facts">
            <div>
              <span>DATE</span>
              <strong>{reservation?.reservation_date ?? '--'}</strong>
            </div>
            <div>
              <span>TIME</span>
              <strong>
                {reservation?.start_time ?? '--'} — {reservation?.end_time ?? '--'}
              </strong>
            </div>
            <div>
              <span>GUESTS</span>
              <strong>{reservation?.attendees ?? 1} PEOPLE</strong>
            </div>
          </div>
        </div>
        <div className="ticket-stub">
          <span>RESERVATION ID</span>
          <strong>RH-{reservation?.id ?? '--'}</strong>
          <Icon name="calendar" size={44} />
        </div>
      </article>
      <div className="confirmation-actions">
        <Button onClick={() => setPage('bookings')}>
          VIEW BOOKING <Icon name="arrow" />
        </Button>
        <Button variant="white" onClick={() => setPage('dashboard')}>
          BACK TO DASHBOARD
        </Button>
      </div>
    </main>
  )
}

function Bookings({
  user,
  setPage,
  onChanged,
}: {
  user: User | null
  setPage: (page: Page) => void
  onChanged: () => void
}) {
  const [tab, setTab] = useState('All')
  const [items, setItems] = useState<Reservation[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const tabs = ['All', 'Pending', 'Confirmed', 'Rejected', 'Cancelled', 'Completed']

  const loadBookings = useCallback(async () => {
    if (!user) return
    setLoading(true)
    setError('')
    try {
      const data = await api.getMyReservations(tab)
      setItems(data.reservations)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load reservations')
    } finally {
      setLoading(false)
    }
  }, [user, tab])

  useEffect(() => {
    loadBookings()
  }, [loadBookings])

  const handleCancel = async (id: number) => {
    try {
      await api.cancelReservation(id, 'Cancelled from ReserveHub UI')
      await loadBookings()
      onChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to cancel reservation')
    }
  }

  if (!user) {
    return (
      <main>
        <div className="empty-state">
          <Sticker>SIGN IN REQUIRED</Sticker>
          <h2>VIEW YOUR RESERVATIONS</h2>
          <p>Log in with your ReserveHub account to manage your room bookings.</p>
          <div style={{ marginTop: 20 }}>
            <Button onClick={() => setPage('login')}>
              GO TO LOGIN <Icon name="arrow" />
            </Button>
          </div>
        </div>
      </main>
    )
  }

  return (
    <main>
      <section className="page-intro compact-intro">
        <Sticker className="blue-sticker">STAY ORGANIZED!</Sticker>
        <h1>
          YOUR <span>PLANS!</span>
        </h1>
        <p>Every reservation, all in one colorful place.</p>
      </section>
      <div className="tabs">
        {tabs.map((t) => (
          <button key={t} className={tab === t ? 'active' : ''} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </div>
      {error && <div className="form-error">! {error}</div>}
      <section className="booking-list">
        {loading && <p>Loading reservations...</p>}
        {items.map((b, i) => (
          <article className="booking-row" key={b.id}>
            <div className={`booking-mark color-${i % 4}`}>
              <Icon name="calendar" size={30} />
            </div>
            <div>
              <span className="row-label">RH-{b.id}</span>
              <h3>{b.room?.room_name ?? `Room #${b.room_id}`}</h3>
            </div>
            <div>
              <span className="row-label">DATE</span>
              <strong>{b.reservation_date}</strong>
            </div>
            <div>
              <span className="row-label">TIME</span>
              <strong>
                {b.start_time} — {b.end_time}
              </strong>
            </div>
            <Badge
              tone={
                b.status === 'Confirmed'
                  ? 'teal'
                  : b.status === 'Pending'
                    ? 'yellow'
                    : b.status === 'Cancelled' || b.status === 'Rejected'
                      ? 'pink'
                      : 'blue'
              }
            >
              {b.status.toUpperCase()}
            </Badge>
            {b.status === 'Pending' || b.status === 'Confirmed' ? (
              <Button variant="white" onClick={() => handleCancel(b.id)}>
                CANCEL
              </Button>
            ) : (
              <span />
            )}
          </article>
        ))}
        {!loading && !items.length && (
          <div className="empty-state small">
            <h2>NOTHING HERE YET!</h2>
            <p>No {tab === 'All' ? '' : tab.toLowerCase()} reservations to show.</p>
          </div>
        )}
      </section>
    </main>
  )
}

function Admin({
  setPage,
  user,
  onRoomsChanged,
}: {
  setPage: (page: Page) => void
  user: User | null
  onRoomsChanged: () => void
}) {
  const [section, setSection] = useState('Overview')
  const [stats, setStats] = useState<AdminStatistics | null>(null)
  const [rooms, setRooms] = useState<Room[]>([])
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [users, setUsers] = useState<User[]>([])
  const [error, setError] = useState('')
  const [showAddRoom, setShowAddRoom] = useState(false)
  const [newRoom, setNewRoom] = useState({
    room_name: '',
    room_number: '',
    room_type: ROOM_TYPES[0],
    location: '',
    capacity: 10,
    opening_time: '08:00',
    closing_time: '20:00',
    equipment: 'Projector, Whiteboard',
  })

  const loadAdminData = useCallback(async () => {
    if (!user || user.role !== 'admin') return
    setError('')
    try {
      const [s, rm, res, usr] = await Promise.all([
        api.adminGetStatistics(),
        api.getRooms(),
        api.adminGetReservations(),
        api.adminGetUsers(),
      ])
      setStats(s)
      setRooms(rm.rooms)
      setReservations(res.reservations)
      setUsers(usr.users)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load admin data')
    }
  }, [user])

  useEffect(() => {
    loadAdminData()
  }, [loadAdminData])

  const handleReservationStatus = async (
    id: number,
    status: 'Confirmed' | 'Rejected' | 'Completed',
  ) => {
    try {
      await api.adminUpdateReservationStatus(id, status)
      await loadAdminData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Action failed')
    }
  }

  const handleToggleRoomStatus = async (room: Room) => {
    try {
      await api.setRoomStatus(room.id, room.status === 'active' ? 'inactive' : 'active')
      await loadAdminData()
      onRoomsChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update room status')
    }
  }

  const handleCreateRoom = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await api.createRoom(newRoom)
      setShowAddRoom(false)
      setNewRoom({
        room_name: '',
        room_number: '',
        room_type: ROOM_TYPES[0],
        location: '',
        capacity: 10,
        opening_time: '08:00',
        closing_time: '20:00',
        equipment: 'Projector, Whiteboard',
      })
      await loadAdminData()
      onRoomsChanged()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create room')
    }
  }

  const handleToggleUserStatus = async (u: User) => {
    try {
      await api.adminUpdateUserStatus(u.id, !u.is_active)
      await loadAdminData()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update user')
    }
  }

  const items = ['Overview', 'Rooms', 'Reservations', 'Users']

  return (
    <div className="admin-shell">
      <aside className="admin-sidebar">
        <Logo compact onClick={() => setPage('dashboard')} />
        <span className="admin-label">ADMIN HQ</span>
        <nav>
          {items.map((item, i) => (
            <button
              className={section === item ? 'active' : ''}
              onClick={() => setSection(item)}
              key={item}
            >
              <Icon name={['home', 'building', 'calendar', 'users'][i]} />
              {item}
            </button>
          ))}
        </nav>
        <button className="admin-logout" onClick={() => setPage('dashboard')}>
          <Icon name="logout" /> EXIT ADMIN
        </button>
      </aside>
      <main className="admin-main">
        <div className="admin-top">
          <div>
            <span className="eyebrow">RESERVEHUB ADMIN</span>
            <h1>{section === 'Overview' ? 'THE CONTROL ROOM!' : section.toUpperCase()}</h1>
          </div>
          <Button
            onClick={() => {
              setSection('Rooms')
              setShowAddRoom((v) => !v)
            }}
          >
            <Icon name="plus" /> ADD NEW ROOM
          </Button>
        </div>

        {error && <div className="form-error">! {error}</div>}

        {showAddRoom && section === 'Rooms' && (
          <form className="booking-form" style={{ marginBottom: 24 }} onSubmit={handleCreateRoom}>
            <h2>CREATE ROOM</h2>
            <div className="form-grid">
              <label>
                <span>ROOM NAME</span>
                <input
                  value={newRoom.room_name}
                  onChange={(e) => setNewRoom({ ...newRoom, room_name: e.target.value })}
                  required
                />
              </label>
              <label>
                <span>ROOM NUMBER</span>
                <input
                  value={newRoom.room_number}
                  onChange={(e) => setNewRoom({ ...newRoom, room_number: e.target.value })}
                  required
                />
              </label>
              <label>
                <span>ROOM TYPE</span>
                <select
                  value={newRoom.room_type}
                  onChange={(e) => setNewRoom({ ...newRoom, room_type: e.target.value })}
                >
                  {ROOM_TYPES.map((t) => (
                    <option key={t}>{t}</option>
                  ))}
                </select>
              </label>
              <label>
                <span>LOCATION</span>
                <input
                  value={newRoom.location}
                  onChange={(e) => setNewRoom({ ...newRoom, location: e.target.value })}
                  required
                />
              </label>
              <label>
                <span>CAPACITY</span>
                <input
                  type="number"
                  min={1}
                  value={newRoom.capacity}
                  onChange={(e) => setNewRoom({ ...newRoom, capacity: Number(e.target.value) })}
                  required
                />
              </label>
              <label>
                <span>OPENING TIME</span>
                <input
                  type="time"
                  value={newRoom.opening_time}
                  onChange={(e) => setNewRoom({ ...newRoom, opening_time: e.target.value })}
                  required
                />
              </label>
              <label>
                <span>CLOSING TIME</span>
                <input
                  type="time"
                  value={newRoom.closing_time}
                  onChange={(e) => setNewRoom({ ...newRoom, closing_time: e.target.value })}
                  required
                />
              </label>
            </div>
            <div style={{ marginTop: 14, display: 'flex', gap: 10 }}>
              <Button type="submit">SAVE ROOM</Button>
              <Button variant="white" onClick={() => setShowAddRoom(false)}>
                CANCEL
              </Button>
            </div>
          </form>
        )}

        {section === 'Overview' && (
          <>
            <section className="stats-row admin-stats">
              {[
                ['TOTAL ROOMS', String(stats?.total_rooms ?? 0), 'orange'],
                ['CUSTOMERS', String(stats?.total_customers ?? 0), 'blue'],
                ['TOTAL BOOKINGS', String(stats?.total_reservations ?? 0), 'teal'],
                ['PENDING', String(stats?.pending_reservations ?? 0), 'pink'],
              ].map(([label, value, color]) => (
                <article className={`stat-card ${color}`} key={label}>
                  <div>
                    <span>{label}</span>
                    <strong>{value}</strong>
                  </div>
                  <Icon name="arrow" />
                </article>
              ))}
            </section>
          </>
        )}

        {(section === 'Overview' || section === 'Reservations') && (
          <section className="table-card" style={{ marginTop: 24 }}>
            <div className="card-heading">
              <div>
                <span className="eyebrow">MANAGEMENT</span>
                <h2>RESERVATIONS</h2>
              </div>
            </div>
            <div className="data-table">
              <div className="table-head">
                <span>ID / ROOM</span>
                <span>CUSTOMER</span>
                <span>DATE &amp; TIME</span>
                <span>STATUS</span>
                <span>ACTION</span>
              </div>
              {reservations.map((r) => (
                <div className="table-row" key={r.id}>
                  <span>
                    RH-{r.id} · {r.room?.room_number ?? r.room_id}
                  </span>
                  <span>{r.user?.name ?? `User #${r.user_id}`}</span>
                  <span>
                    {r.reservation_date} · {r.start_time}–{r.end_time}
                  </span>
                  <Badge
                    tone={
                      r.status === 'Confirmed'
                        ? 'teal'
                        : r.status === 'Pending'
                          ? 'yellow'
                          : 'pink'
                    }
                  >
                    {r.status}
                  </Badge>
                  <span style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                    {r.status === 'Pending' && (
                      <>
                        <button
                          className="table-action"
                          onClick={() => handleReservationStatus(r.id, 'Confirmed')}
                        >
                          APPROVE
                        </button>
                        <button
                          className="table-action"
                          onClick={() => handleReservationStatus(r.id, 'Rejected')}
                        >
                          REJECT
                        </button>
                      </>
                    )}
                    {r.status === 'Confirmed' && (
                      <button
                        className="table-action"
                        onClick={() => handleReservationStatus(r.id, 'Completed')}
                      >
                        COMPLETE
                      </button>
                    )}
                  </span>
                </div>
              ))}
            </div>
          </section>
        )}

        {section === 'Rooms' && (
          <section className="table-card">
            <div className="card-heading">
              <div>
                <span className="eyebrow">MANAGEMENT</span>
                <h2>ROOMS</h2>
              </div>
            </div>
            <div className="data-table">
              <div className="table-head">
                <span>ROOM</span>
                <span>LOCATION</span>
                <span>CAPACITY</span>
                <span>STATUS</span>
                <span>ACTION</span>
              </div>
              {rooms.map((rm) => (
                <div className="table-row" key={rm.id}>
                  <span>
                    {rm.room_number} · {rm.room_name}
                  </span>
                  <span>{rm.location}</span>
                  <span>{rm.capacity} people</span>
                  <Badge tone={rm.status === 'active' ? 'teal' : 'pink'}>{rm.status}</Badge>
                  <button className="table-action" onClick={() => handleToggleRoomStatus(rm)}>
                    {rm.status === 'active' ? 'DEACTIVATE' : 'ACTIVATE'}
                  </button>
                </div>
              ))}
            </div>
          </section>
        )}

        {section === 'Users' && (
          <section className="table-card">
            <div className="card-heading">
              <div>
                <span className="eyebrow">MANAGEMENT</span>
                <h2>USERS</h2>
              </div>
            </div>
            <div className="data-table">
              <div className="table-head">
                <span>NAME</span>
                <span>EMAIL</span>
                <span>ROLE</span>
                <span>STATUS</span>
                <span>ACTION</span>
              </div>
              {users.map((u) => (
                <div className="table-row" key={u.id}>
                  <span>{u.name}</span>
                  <span>{u.email}</span>
                  <span>{u.role}</span>
                  <Badge tone={u.is_active ? 'teal' : 'pink'}>
                    {u.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                  {u.id !== user?.id && (
                    <button className="table-action" onClick={() => handleToggleUserStatus(u)}>
                      {u.is_active ? 'DEACTIVATE' : 'ACTIVATE'}
                    </button>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}
      </main>
    </div>
  )
}

function Login({
  setPage,
  onAuthSuccess,
}: {
  setPage: (page: Page) => void
  onAuthSuccess: (user: User, token: string) => void
}) {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      if (mode === 'register') {
        await api.register(name, email, password)
      }
      const res = await api.login(email, password)
      onAuthSuccess(res.user, res.access_token)
      setPage(res.user.role === 'admin' ? 'admin' : 'dashboard')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Authentication failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <div className="login-art">
        <Logo onClick={() => setPage('dashboard')} />
        <div className="login-image">
          <img src="/assets/reservehub-team.png" alt="Team meeting illustration" />
          <Sticker className="burst">
            LET&apos;S
            <br />
            GET
            <br />
            STARTED!
          </Sticker>
        </div>
        <p>BRIGHT ROOMS. BIG IDEAS. ZERO FUSS.</p>
      </div>
      <form className="login-form" onSubmit={handleSubmit}>
        <Sticker className="pink-sticker">
          {mode === 'login' ? 'WELCOME BACK!' : 'JOIN RESERVEHUB!'}
        </Sticker>
        <h1>
          {mode === 'login' ? (
            <>
              READY TO
              <br />
              MAKE <span>ROOM?</span>
            </>
          ) : (
            <>
              CREATE
              <br />
              <span>ACCOUNT</span>
            </>
          )}
        </h1>
        <p>
          {mode === 'login'
            ? 'Sign in and find your next favorite workspace.'
            : 'Register as a customer to start reserving rooms.'}
        </p>
        {mode === 'register' && (
          <label>
            <span>FULL NAME</span>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Jordan Doe"
              required
            />
          </label>
        )}
        <label>
          <span>EMAIL ADDRESS</span>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="alice@reservehub.local"
            required
          />
        </label>
        <label>
          <span>PASSWORD</span>
          <div className="password-field">
            <input
              type={show ? 'text' : 'password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
            />
            <button type="button" onClick={() => setShow(!show)}>
              {show ? 'HIDE' : 'SHOW'}
            </button>
          </div>
        </label>
        {error && <div className="form-error">! {error}</div>}
        <Button type="submit" disabled={submitting}>
          {submitting ? 'PLEASE WAIT...' : mode === 'login' ? 'LOGIN' : 'REGISTER'}{' '}
          <Icon name="arrow" />
        </Button>
        <div className="divider">
          <span>OR</span>
        </div>
        <p className="signup-note">
          {mode === 'login' ? 'New around here? ' : 'Already have an account? '}
          <button
            type="button"
            onClick={() => {
              setMode(mode === 'login' ? 'register' : 'login')
              setError('')
            }}
          >
            {mode === 'login' ? 'CREATE AN ACCOUNT' : 'SIGN IN INSTEAD'}
          </button>
        </p>
      </form>
    </main>
  )
}

export default function App() {
  const [page, setPage] = useState<Page>('dashboard')
  const [user, setUser] = useState<User | null>(null)
  const [rooms, setRooms] = useState<Room[]>([])
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [selectedRoom, setSelectedRoom] = useState<Room | null>(null)
  const [lastBooking, setLastBooking] = useState<Reservation | null>(null)

  const refreshRooms = useCallback(async () => {
    try {
      const data = await api.getRooms()
      setRooms(data.rooms)
      setSelectedRoom((prev) => prev ?? data.rooms[0] ?? null)
    } catch {
      // Backend may still be starting
    }
  }, [])

  const refreshMyReservations = useCallback(async (activeUser: User | null) => {
    if (!activeUser) {
      setReservations([])
      return
    }
    try {
      const data = await api.getMyReservations()
      setReservations(data.reservations)
    } catch {
      setReservations([])
    }
  }, [])

  useEffect(() => {
    refreshRooms()
    if (getStoredToken()) {
      api
        .getMe()
        .then((res) => {
          setUser(res.user)
          refreshMyReservations(res.user)
        })
        .catch(() => {
          setStoredToken(null)
          setUser(null)
        })
    }
  }, [refreshRooms, refreshMyReservations])

  const handleAuthSuccess = (loggedInUser: User, token: string) => {
    setStoredToken(token)
    setUser(loggedInUser)
    refreshMyReservations(loggedInUser)
  }

  const handleLogout = async () => {
    try {
      await api.logout()
    } catch {
      // Ignore if token already expired
    }
    setStoredToken(null)
    setUser(null)
    setReservations([])
    setPage('dashboard')
  }

  if (page === 'login') {
    return <Login setPage={setPage} onAuthSuccess={handleAuthSuccess} />
  }
  if (page === 'admin') {
    if (user?.role !== 'admin') {
      return <Login setPage={setPage} onAuthSuccess={handleAuthSuccess} />
    }
    return <Admin setPage={setPage} user={user} onRoomsChanged={refreshRooms} />
  }

  return (
    <div className="app-shell">
      <Header page={page} setPage={setPage} user={user} onLogout={handleLogout} />
      {page === 'dashboard' && (
        <Dashboard setPage={setPage} user={user} rooms={rooms} reservations={reservations} />
      )}
      {page === 'explore' && (
        <Explore
          setPage={setPage}
          setSelected={(rm) => {
            setSelectedRoom(rm)
          }}
        />
      )}
      {page === 'room' && selectedRoom && (
        <RoomDetail
          room={selectedRoom}
          user={user}
          setPage={setPage}
          onBooked={(res) => {
            setLastBooking(res)
            refreshMyReservations(user)
          }}
        />
      )}
      {page === 'confirmation' && selectedRoom && (
        <Confirmation reservation={lastBooking} room={selectedRoom} setPage={setPage} />
      )}
      {page === 'bookings' && (
        <Bookings
          user={user}
          setPage={setPage}
          onChanged={() => refreshMyReservations(user)}
        />
      )}
      <footer>
        <Logo compact onClick={() => setPage('dashboard')} />
        <p>ROOM FOR EVERY IDEA.</p>
        <span>© 2026 RESERVEHUB</span>
      </footer>
    </div>
  )
}
