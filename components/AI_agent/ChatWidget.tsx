import { useState, useRef, useEffect } from "react";

export default function ChatWidget() {
    const [open, setOpen] = useState(false);
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const bottomRef = useRef(null);

    // tự cuộn xuống tin nhắn mới nhất
    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, loading, open]);

    const send = async () => {
        if (!input.trim() || loading) return;
        const next = [...messages, { role: "user", content: input }];
        setMessages(next);
        setInput("");
        setLoading(true);
        try {
            const res = await fetch("http://localhost:8000/api/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ messages: next }),
            });
            const data = await res.json();
            setMessages([...next, { role: "assistant", content: data.reply }]);
        } catch (e) {
            setMessages([...next, { role: "assistant", content: "Có lỗi, thử lại nhé." }]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed bottom-4 right-4 md:bottom-10 md:right-8 z-[9999]">
            {/* Khung chat */}
            {open && (
                <div className="mb-3 flex h-[500px] w-[360px] max-w-[calc(100vw-3rem)] flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
                    {/* Header */}
                    <div className="flex items-center justify-between bg-[#6c5ce7] px-4 py-3 text-white">
                        <b>Trợ lý AI</b>
                        <button
                            onClick={() => setOpen(false)}
                            className="text-lg leading-none hover:opacity-80"
                            aria-label="Đóng"
                        >
                            ✕
                        </button>
                    </div>

                    {/* Tin nhắn */}
                    <div className="flex-1 overflow-y-auto bg-[#f7f7fb] p-3">
                        {messages.length === 0 && (
                            <p className="text-center text-gray-400">
                                Xin chào! Mình có thể giúp gì cho bạn?
                            </p>
                        )}
                        {messages.map((m, i) => (
                            <div
                                key={i}
                                className={`mb-2 flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                            >
                                <span
                                    className={`max-w-[80%] whitespace-pre-wrap rounded-2xl px-3 py-2 ${m.role === "user"
                                        ? "bg-[#6c5ce7] text-white"
                                        : "border border-[#e5e5ef] bg-white text-gray-800"
                                        }`}
                                >
                                    {m.content}
                                </span>
                            </div>
                        ))}
                        {loading && <p className="text-gray-400">AI đang trả lời...</p>}
                        <div ref={bottomRef} />
                    </div>

                    {/* Ô nhập */}
                    <div className="flex gap-2 border-t border-gray-100 p-2.5">
                        <input
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyDown={(e) => e.key === "Enter" && send()}
                            placeholder="Nhập câu hỏi..."
                            className="flex-1 rounded-full border border-gray-300 px-3 py-2 outline-none focus:border-[#6c5ce7]"
                        />
                        <button
                            onClick={send}
                            disabled={loading}
                            className="rounded-full bg-[#6c5ce7] px-4 text-white transition hover:bg-[#5b4bd5] disabled:opacity-50"
                        >
                            Gửi
                        </button>
                    </div>
                </div>
            )}

            {/* Icon AI nổi */}
            <div className="flex justify-end">
                <button
                    onClick={() => setOpen(!open)}
                    aria-label="Mở trợ lý AI"
                    className="flex h-14 w-14 items-center justify-center rounded-full bg-[linear-gradient(135deg,#6c5ce7,#a29bfe)] shadow-lg shadow-[#6c5ce7]/50 transition hover:scale-105"
                >
                    <svg width="28" height="28" viewBox="0 0 24 24" fill="#fff">
                        <path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4L12 2z" />
                        <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z" />
                    </svg>
                </button>
            </div>
        </div>
    );
}