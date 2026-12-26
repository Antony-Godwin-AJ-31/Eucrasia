import React, { useEffect, useRef } from 'react';
import { Button } from '@/components/ui/Button';

interface VideoCallOverlayProps {
  roomId: string;
  onClose: () => void;
  userName: string;
}

export function VideoCallOverlay({ roomId, onClose, userName }: VideoCallOverlayProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const apiRef = useRef<any>(null);

  useEffect(() => {
    // Sanitize room ID for Jitsi
    const cleanRoomId = roomId.replace(/[^a-zA-Z0-9]/g, '').substring(0, 20);
    const fullRoomName = `eucrasia-consultation-${cleanRoomId}`;

    const loadJitsiScript = () => {
      let script = document.getElementById('jitsi-script') as HTMLScriptElement;
      if (!script) {
        script = document.createElement('script');
        script.id = 'jitsi-script';
        script.src = 'https://meet.jit.si/external_api.js';
        script.async = true;
        document.body.appendChild(script);
      }
      return new Promise<void>((resolve) => {
        if ((window as any).JitsiMeetExternalAPI) {
          resolve();
        } else {
          script.onload = () => resolve();
        }
      });
    };

    let isMounted = true;

    loadJitsiScript().then(() => {
      if (!isMounted || !containerRef.current) return;
      
      const domain = 'meet.jit.si';
      const options = {
        roomName: fullRoomName,
        width: '100%',
        height: '100%',
        parentNode: containerRef.current,
        userInfo: {
          displayName: userName
        },
        configOverwrite: {
          prejoinPageEnabled: false,
          prejoinConfig: { enabled: false },
          disableDeepLinking: true
        },
        interfaceConfigOverwrite: {
          SHOW_JITSI_WATERMARK: false,
          SHOW_PROMO_CLOSE_PAGE: false
        }
      };

      const api = new (window as any).JitsiMeetExternalAPI(domain, options);
      apiRef.current = api;

      // When the user hangs up, close the overlay automatically
      api.addListener('readyToClose', () => {
        onClose();
      });
      api.addListener('videoConferenceLeft', () => {
        onClose();
      });
    });

    return () => {
      isMounted = false;
      if (apiRef.current) {
        apiRef.current.dispose();
      }
    };
  }, [roomId, userName, onClose]);

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black">
      <div className="flex items-center justify-between p-4 bg-pb-950 border-b border-border-subtle">
        <div className="flex items-center gap-2">
          <h2 className="text-white font-bold">Secure Video Consultation</h2>
          <span className="text-xs text-text-muted ml-2">TLS-encrypted session</span>
        </div>
        <Button variant="ghost" onClick={onClose} className="text-red-400 hover:text-red-300 hover:bg-red-400/10">
          Leave Call
        </Button>
      </div>
      <div className="flex-1 w-full h-full" ref={containerRef} />
    </div>
  );
}
