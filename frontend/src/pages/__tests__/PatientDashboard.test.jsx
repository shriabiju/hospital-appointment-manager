import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import PatientDashboard from '../PatientDashboard'
import api from '../../services/api'

vi.mock('../../services/api')

beforeEach(() => vi.clearAllMocks())

function renderDashboard() {
  return render(
    <MemoryRouter>
      <PatientDashboard />
    </MemoryRouter>
  )
}

describe('PatientDashboard', () => {
  it('shows a loading state before data arrives', () => {
    api.get.mockReturnValue(new Promise(() => {})) // never resolves
    renderDashboard()
    expect(screen.getByText(/loading your appointments/i)).toBeInTheDocument()
  })

  it('shows an empty state with a booking link when there are no upcoming appointments', async () => {
    api.get.mockResolvedValue({ data: [] })
    renderDashboard()
    await waitFor(() => expect(screen.getByText(/no upcoming appointments/i)).toBeInTheDocument())
    expect(screen.getAllByText('Find a doctor').length).toBeGreaterThan(0)
  })

  it('splits appointments into Upcoming and Past sections correctly', async () => {
    api.get.mockResolvedValue({
      data: [
        { id: '1', doctor_name: 'Smith', specialisation: 'Cardiology', slot_start: '2026-09-07T10:00:00', slot_end: '2026-09-07T10:30:00', status: 'confirmed', urgency_level: null },
        { id: '2', doctor_name: 'Jones', specialisation: 'Dermatology', slot_start: '2026-08-01T09:00:00', slot_end: '2026-08-01T09:30:00', status: 'completed', urgency_level: null },
        { id: '3', doctor_name: 'Lee', specialisation: 'General', slot_start: '2026-08-15T11:00:00', slot_end: '2026-08-15T11:30:00', status: 'cancelled', urgency_level: null },
      ],
    })
    renderDashboard()

    await waitFor(() => expect(screen.getByText('Dr. Smith')).toBeInTheDocument())
    expect(screen.getByText('Upcoming')).toBeInTheDocument()
    expect(screen.getByText('Past')).toBeInTheDocument()
    expect(screen.getByText('Dr. Jones')).toBeInTheDocument()
    expect(screen.getByText('Dr. Lee')).toBeInTheDocument()
  })

  it('shows an urgency badge when urgency_level is set', async () => {
    api.get.mockResolvedValue({
      data: [
        { id: '1', doctor_name: 'Smith', specialisation: 'Cardiology', slot_start: '2026-09-07T10:00:00', slot_end: '2026-09-07T10:30:00', status: 'confirmed', urgency_level: 'High' },
      ],
    })
    renderDashboard()
    await waitFor(() => expect(screen.getByText('High')).toBeInTheDocument())
  })

  it('shows an error message if the request fails', async () => {
    api.get.mockRejectedValue(new Error('network error'))
    renderDashboard()
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/could not load/i))
  })

  it('does not render a Past section when there are no past appointments', async () => {
    api.get.mockResolvedValue({
      data: [
        { id: '1', doctor_name: 'Smith', specialisation: 'Cardiology', slot_start: '2026-09-07T10:00:00', slot_end: '2026-09-07T10:30:00', status: 'held', urgency_level: null },
      ],
    })
    renderDashboard()
    await waitFor(() => expect(screen.getByText('Dr. Smith')).toBeInTheDocument())
    expect(screen.queryByText('Past')).not.toBeInTheDocument()
  })
})
