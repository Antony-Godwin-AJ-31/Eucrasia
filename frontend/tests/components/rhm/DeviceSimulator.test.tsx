import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { DeviceSimulator } from '@/components/modules/rhm/DeviceSimulator';

const { fetchDashboard, addDevice, listDevices, updateDeviceStatus, ingestBatch } = vi.hoisted(() => ({
  fetchDashboard: vi.fn(),
  addDevice: vi.fn(),
  listDevices: vi.fn(),
  updateDeviceStatus: vi.fn(),
  ingestBatch: vi.fn(),
}));

vi.mock('@/lib/api/rhm', () => ({
  listDevices,
  updateDeviceStatus,
  ingestBatch,
}));

vi.mock('@/stores/rhmStore', () => ({
  useRHMStore: Object.assign(
    (selector: (state: { fetchDashboard: typeof fetchDashboard }) => unknown) => selector({ fetchDashboard }),
    { getState: () => ({ addDevice }) },
  ),
}));

describe('live wearable readings', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    listDevices.mockResolvedValue([]);
    addDevice.mockResolvedValue({ id: 'device-1' });
    updateDeviceStatus.mockResolvedValue(undefined);
    ingestBatch.mockResolvedValue([]);
  });

  it('requests valid health services and sends live heart-rate notifications to the health record', async () => {
    let heartRateListener: ((event: { target?: { value?: DataView } }) => void) | undefined;
    const heartRateCharacteristic = {
      value: undefined,
      startNotifications: vi.fn().mockResolvedValue(undefined),
      stopNotifications: vi.fn().mockResolvedValue(undefined),
      addEventListener: vi.fn((_type: string, listener: typeof heartRateListener) => { heartRateListener = listener; }),
    };
    const server = {
      connected: true,
      getPrimaryService: vi.fn(async (service: string) => {
        if (service === '0000180d-0000-1000-8000-00805f9b34fb') {
          return { getCharacteristic: async () => heartRateCharacteristic };
        }
        throw new Error('service unavailable');
      }),
      disconnect: vi.fn(),
    };
    const device = {
      id: 'wearable-1',
      name: 'Test wearable',
      gatt: { connect: vi.fn().mockResolvedValue(server) },
      addEventListener: vi.fn(),
    };
    const requestDevice = vi.fn().mockResolvedValue(device);
    Object.defineProperty(navigator, 'bluetooth', { configurable: true, value: { requestDevice } });

    render(<DeviceSimulator />);
    fireEvent.click(screen.getByRole('button', { name: 'Connect wearable' }));

    await screen.findByText('Connected to Test wearable. Live readings sync while this page remains open.');
    expect(requestDevice).toHaveBeenCalledWith(expect.objectContaining({
      optionalServices: expect.arrayContaining([
        '0000180d-0000-1000-8000-00805f9b34fb',
        '00001822-0000-1000-8000-00805f9b34fb',
      ]),
    }));
    expect(server.getPrimaryService).toHaveBeenCalledWith('0000180d-0000-1000-8000-00805f9b34fb');

    await act(async () => {
      heartRateListener?.({ target: { value: new DataView(new Uint8Array([0, 72]).buffer) } });
    });

    await waitFor(() => expect(ingestBatch).toHaveBeenCalledWith([
      expect.objectContaining({ vital_type: 'HEART_RATE', value: 72, unit: 'bpm', device_id: 'device-1' }),
    ]));
    expect(fetchDashboard).toHaveBeenCalled();
  });
});
