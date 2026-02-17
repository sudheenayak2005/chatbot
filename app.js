export default {
  async fetch(request) {
    const url = new URL(request.url).searchParams.get("url");

    if (!url) return new Response("URL missing", { status: 400 });

    const response = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Accept-Language": "en-US,en;q=0.9",
        Referer: "https://google.com/",
      },
    });

    const text = await response.text();
    return new Response(text, {
      status: 200,
      headers: { "Access-Control-Allow-Origin": "*" },
    });
  },
};
