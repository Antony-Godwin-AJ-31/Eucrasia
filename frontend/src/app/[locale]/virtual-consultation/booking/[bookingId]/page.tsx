"use client";
import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { PageTransition } from "@/components/motion/PageTransition";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { getBooking, getPractitionerBooking, submitReview, BookingResponse, updateBookingStatus } from "@/lib/api/bookings";
import { VideoCallOverlay } from "@/components/modules/VideoCallOverlay";
import { ConsultationChat } from "@/components/modules/ConsultationChat";
import { useAuthStore } from "@/stores/authStore";

export default function BookingStatusPage() {
  const params = useParams();
  const locale = (params?.locale as string) || "en";
  const bookingId = params?.bookingId as string;
  const router = useRouter();

  const [booking, setBooking] = useState<BookingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showVideo, setShowVideo] = useState(false);
  
  // Review state
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState("");
  const [reviewSubmitted, setReviewSubmitted] = useState(false);
  const [submittingReview, setSubmittingReview] = useState(false);

  const { isAuthenticated, practitioner } = useAuthStore();
  const isPractitioner = isAuthenticated && practitioner !== null;
  const [completing, setCompleting] = useState(false);

  const handleComplete = async () => {
    setCompleting(true);
    try {
      await updateBookingStatus(bookingId, 'COMPLETED');
      await fetchBooking();
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message || "Failed to complete consultation");
    } finally {
      setCompleting(false);
    }
  };

  const handleJoinCall = async () => {
    if (isPractitioner && booking?.status === 'CONFIRMED') {
      try {
        await updateBookingStatus(bookingId, 'IN_PROGRESS');
        await fetchBooking();
      } catch (err) {
        console.error("Failed to update status", err);
      }
    }
    setShowVideo(true);
  };

  const fetchBooking = async () => {
    try {
      let data;
      if (isPractitioner) {
        data = await getPractitionerBooking(bookingId);
      } else {
        data = await getBooking(bookingId);
      }
      setBooking(data);
    } catch (err) {
      setError("Failed to load booking details.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (bookingId) fetchBooking();
  }, [bookingId]);

  useEffect(() => {
    if (booking?.status === 'CONFIRMED' || booking?.status === 'IN_PROGRESS') {
      const interval = setInterval(fetchBooking, 10000); // 10s polling
      return () => clearInterval(interval);
    }
  }, [booking?.status, bookingId]);

  const handleReviewSubmit = async () => {
    if (rating === 0) return;
    setSubmittingReview(true);
    try {
      await submitReview({
        booking_id: bookingId,
        rating,
        comment
      });
      setReviewSubmitted(true);
    } catch (err) {
      alert("Failed to submit review");
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) return <div className="p-12 text-center text-white">Loading booking details...</div>;
  if (!booking) return <div className="p-12 text-center text-white">{error}</div>;

  const isActive = booking.status === 'CONFIRMED' || booking.status === 'IN_PROGRESS';
  const isCompleted = booking.status === 'COMPLETED';

  const getStatusDisplay = () => {
    switch (booking.status) {
      case 'CONFIRMED': return { icon: 'OK', color: 'text-green-400', bg: 'bg-green-400/10 border-green-400/30', text: 'Booking Confirmed' };
      case 'IN_PROGRESS': return { icon: 'LIVE', color: 'text-blue-400', bg: 'bg-blue-400/10 border-blue-400/30', text: 'Consultation In Progress' };
      case 'COMPLETED': return { icon: 'DONE', color: 'text-green-400', bg: 'bg-green-400/10 border-green-400/30', text: 'Consultation Completed' };
      case 'CANCELLED': return { icon: 'X', color: 'text-red-400', bg: 'bg-red-400/10 border-red-400/30', text: 'Booking Cancelled' };
      default: return { icon: 'INFO', color: 'text-gray-400', bg: 'bg-gray-800 border-gray-600', text: booking.status };
    }
  };

  const statusDisplay = getStatusDisplay();

  return (
    <PageTransition>
      <div className="flex-1 w-full max-w-4xl mx-auto px-4 py-8 space-y-6 pb-24">
        
        <div className="flex justify-between items-center mb-4">
          <h1 className="text-3xl font-bold text-white">Consultation Details</h1>
          <Button variant="ghost" onClick={() => router.push(`/${locale}/virtual-consultation/browse`)}>Back to Directory</Button>
        </div>

        {/* Status Card */}
        <div className={`p-6 rounded-3xl border flex items-center gap-4 ${statusDisplay.bg}`}>
          <span className="text-4xl">{statusDisplay.icon}</span>
          <div>
            <h2 className={`text-xl font-bold ${statusDisplay.color}`}>{statusDisplay.text}</h2>
            <p className="text-text-secondary text-sm">Booking ID: {booking.id.substring(0,8)}</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Details */}
          <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 space-y-4">
            <h3 className="text-lg font-bold text-white mb-4">Appointment Info</h3>
            
            <div className="space-y-3 text-sm">
              <div className="flex justify-between border-b border-border-subtle pb-2">
                <span className="text-text-muted">Practitioner</span>
                <span className="text-white font-bold">{booking.practitioner_name || 'Assigned Practitioner'}</span>
              </div>
              <div className="flex justify-between border-b border-border-subtle pb-2">
                <span className="text-text-muted">Patient Name</span>
                <span className="text-white">{booking.patient_name}</span>
              </div>
              <div className="flex justify-between border-b border-border-subtle pb-2">
                <span className="text-text-muted">Mode</span>
                <span className="text-white flex items-center gap-1">
                  {booking.consultation_mode}
                </span>
              </div>
              <div className="flex justify-between border-b border-border-subtle pb-2">
                <span className="text-text-muted">Scheduled For</span>
                <span className="text-white">{booking.scheduled_time ? new Date(booking.scheduled_time).toLocaleString() : 'Immediate (Now)'}</span>
              </div>
            </div>
          </div>

          {/* Meeting Link Area */}
          {isActive && (
            <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 flex flex-col justify-center space-y-4">
              <h3 className="text-lg font-bold text-white text-center">Join Consultation</h3>
              
              {booking.consultation_mode.includes('Video') ? (
                <Button variant="primary" size="lg" className="w-full h-16 text-lg shadow-[0_0_20px_rgba(34,197,94,0.3)] hover:shadow-[0_0_30px_rgba(34,197,94,0.5)]" onClick={handleJoinCall}>
                  Join Video Call
                </Button>
              ) : (
                <div className="bg-[#070B22] border border-border-subtle p-4 rounded-xl text-center text-text-secondary">
                  The practitioner will call you on your provided phone number shortly.
                </div>
              )}
              
              <div className="flex gap-2">
                {booking.patient_phone && (
                  <Button variant="secondary" className="flex-1" onClick={() => window.open(`https://wa.me/${booking.patient_phone!.replace(/\+/g, '')}?text=Join+my+consultation:+${encodeURIComponent(booking.meeting_link)}`, '_blank')}>
                    Share to WhatsApp
                  </Button>
                )}
                <Button variant="ghost" className="flex-1 bg-pb-800" onClick={() => { navigator.clipboard.writeText(booking.meeting_link); alert('Link copied!'); }}>
                  Copy Link
                </Button>
              </div>
              
              {isPractitioner && (
                <Button variant="secondary" size="lg" className="w-full mt-4 bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30 border border-yellow-500/30" isLoading={completing} onClick={handleComplete}>
                  Mark as Completed
                </Button>
              )}
            </div>
          )}

          {/* Prescription Area */}
          {isCompleted && booking.prescription_summary && (
            <div className="bg-pb-900 border border-ga-400/50 rounded-3xl p-6 space-y-4">
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-bold text-white">Prescription & Notes</h3>
              </div>
              <div className="bg-[#070B22] border border-border-subtle p-4 rounded-xl text-white text-sm whitespace-pre-wrap">
                {booking.prescription_summary}
              </div>
              {booking.practitioner_notes && (
                <div className="bg-[#070B22] border border-border-subtle p-4 rounded-xl text-white text-sm whitespace-pre-wrap mt-2">
                  <span className="text-ga-400 font-bold block mb-1">Notes:</span>
                  {booking.practitioner_notes}
                </div>
              )}
            </div>
          )}

          {/* Review Area */}
          {isCompleted && !reviewSubmitted && (
            <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 space-y-4">
              <h3 className="text-lg font-bold text-white">Rate your experience</h3>
              <div className="flex justify-center gap-2 text-lg">
                {[1, 2, 3, 4, 5].map(star => (
                  <button key={star} onClick={() => setRating(star)} className={`px-3 py-1.5 rounded-lg border font-bold ${rating >= star ? 'bg-amber-400 text-slate-900 border-amber-400' : 'text-gray-400 border-slate-700'}`}>{star}</button>
                ))}
              </div>
              <textarea 
                className="w-full bg-[#070B22] border border-border-subtle rounded-xl p-3 text-sm text-white focus:outline-none focus:border-ga-400"
                placeholder="Leave a comment (optional)..."
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                rows={3}
              />
              <Button variant="primary" className="w-full" disabled={rating === 0 || submittingReview} isLoading={submittingReview} onClick={handleReviewSubmit}>
                Submit Review
              </Button>
            </div>
          )}
          
          {isCompleted && reviewSubmitted && (
            <div className="bg-pb-900 border border-border-subtle rounded-3xl p-6 flex flex-col items-center justify-center text-center">
              <span className="text-4xl mb-2">⭐</span>
              <h3 className="text-lg font-bold text-white">Thank you for your review!</h3>
              <p className="text-text-muted text-sm">Your feedback helps improve our services.</p>
            </div>
          )}
        </div>

        {/* Chat Section */}
        {isActive && (
          <div className="mt-8 border border-border-subtle rounded-3xl overflow-hidden shadow-lg h-[400px]">
             <ConsultationChat 
               roomId={bookingId} 
               senderType={isPractitioner ? "practitioner" : "patient"} 
               senderName={isPractitioner ? (booking.practitioner_name || 'Practitioner') : (booking.patient_name || 'Patient')} 
             />
          </div>
        )}

      </div>

      {showVideo && (
        <VideoCallOverlay
          roomId={bookingId}
          userName={isPractitioner ? (booking.practitioner_name || 'Practitioner') : (booking.patient_name || 'Patient')}
          onClose={() => setShowVideo(false)}
        />
      )}
    </PageTransition>
  );
}
