// Three sensors a cockpit made in Lua cannot reach, taken from DCS's own code instead of faked:
//   missile approach warning   the Lua cockpit creates DCS's optical detector avMLWS; it finds missiles by their motors
//   data link                  a terminal on DCS's datalink radio (wRadio.dll) receives what AWACS and fighters send
//   IRST                       an avIRSensor of our own searches with DCS's terrain, sun and line-of-sight checks
//
// The community F-22A mod (github.com/grinnellidesigns/f-22a, GPL-3.0) showed that these interfaces are usable from a
// mod and documents their names and layouts. Those facts are used here; the code is our own (docs/CREDITS.md).
//
// Nothing of this is an official interface, so: it runs only on the exact DCS build it was checked against (DcsBuild.h, tools/native/dcs_build.py),
// each feature has a switch in SU57/features.lua, every call is guarded (Host.cpp), and a feature that faults once
// stays off until DCS is restarted.
#include "Native.h"
#include "DcsBuild.h"
#include "Host.h"
#include "Params.h"
#include <string>
#include <sstream>

namespace su57 { namespace native {
using namespace host;
using namespace build;
namespace {

enum State { OFF = 0, RUNNING = 1, WRONG_BUILD = 2, FAILED = 3, WAITING = 4 };   // NAT_*_STATE

using Fn = void (*)(void*);
struct Build {
    HMODULE cockpit = nullptr, general = nullptr, world = nullptr, core = nullptr, radio = nullptr;
    double (*clock)() = nullptr;
    void* (*ownAircraft)() = nullptr;                 // IwoLA
    void* (*alloc)(std::size_t) = nullptr;            // the C runtime DCS allocates with (ucrtbase), not MinGW's
    void (*release)(void*) = nullptr;
    int state = 0;                                    // 0 not looked at, 1 good, 2 other build
    bool good() {
        if (state) return state == 1;
        if (!GetModuleHandleW(kCockpitBase.name) || !GetModuleHandleW(kWorld.name)) return false;     // too early
        cockpit = module(kCockpitBase.name, kCockpitBase.stamp, kCockpitBase.size);
        general = module(kWorldGeneral.name, kWorldGeneral.stamp, kWorldGeneral.size);
        world = module(kWorld.name, kWorld.stamp, kWorld.size);
        core = module(kEdCore.name, kEdCore.stamp, kEdCore.size);
        radio = module(kWRadio.name, kWRadio.stamp, kWRadio.size);
        HMODULE crt = GetModuleHandleW(L"ucrtbase.dll");
        bool ok = cockpit && general && world && core && radio && crt;
        ok = ok && bind(world, clock, "?GetModelTime@wTime@@SANXZ") && bind(cockpit, ownAircraft, "?c_LA@cockpit@@YAPEAVIwoLA@@XZ")
                && bind(crt, alloc, "malloc") && bind(crt, release, "free");
        void *a = nullptr, *f = nullptr;
        ok = ok && at(cockpit, kMallocSlot, a) && at(cockpit, kFreeSlot, f) && a == reinterpret_cast<void*>(alloc) && f == reinterpret_cast<void*>(release);
        state = ok ? 1 : 2;
        return ok;
    }
    void* ownObject() {                               // our MovingObject
        void* la = ownAircraft();
        auto get = la ? slot<void* (*)(void*)>(la, 40) : nullptr;
        return get ? get(la) : nullptr;
    }
} dcs;

unsigned objectId(const void* moving) { unsigned id = 0; return at(moving, 28, id) ? id : 0; }

// MSVC std::string as DCS's libraries lay it out
struct Text {
    union { const char* ptr; char buf[16]; };
    std::size_t size = 0, capacity = 15;
    Text() { std::memset(buf, 0, sizeof buf); }
    const char* data() const { return capacity > 15 ? ptr : buf; }
};
static_assert(sizeof(Text) == 32, "string layout");

// Cockpit parameters with an index: PRE<i>_NAME
struct Out {
    std::vector<std::string> names; std::vector<Param> p; std::size_t fields;
    Out(const char* pre, int n, std::initializer_list<const char*> f) : fields(f.size()) {
        names.reserve(n * fields);
        for (int i = 1; i <= n; ++i) for (auto* k : f) names.push_back(std::string(pre) + std::to_string(i) + "_" + k);
        for (auto& s : names) p.emplace_back(s.c_str());
    }
    std::size_t rows() const { return p.size() / fields; }
    void set(std::size_t i, std::initializer_list<double> v) { std::size_t k = i * fields; for (double x : v) p[k++].set(x); }
    void hide(std::size_t i) { p[i * fields].set(0); }
};

double wrap(double a) { while (a > 3.14159265358979) a -= 6.28318530717959; while (a < -3.14159265358979) a += 6.28318530717959; return a; }
double heading(const Own& o) { return std::atan2(o.body.f.z, o.body.f.x); }     // clockwise from north

// ------------------------------------------------------------------ missile approach warning
Param mws_on("NAT_MWS"), mws_dev("NAT_MWS_DEV"), mws_state("NAT_MWS_STATE"), mws_seen("NAT_MWS_SEEN"), mws_n("NAT_MWS_N");
struct Mws {
    struct Polar { double az, el, range; };
    void* (*context)() = nullptr;
    void* (*device)(void*, unsigned) = nullptr;
    Fn scan = nullptr, forget = nullptr, slotCtor = nullptr, slotDtor = nullptr;
    const void* (*contacts)(const void*) = nullptr;
    Polar* (*bearing)(void*, Polar*, void*) = nullptr;
    const void* table = nullptr;
    int state = OFF; bool bound = false, was_on = false;
    double last = -1;
    MissileFilter filter;

    bool resolve() {
        if (bound) return true;
        HMODULE c = dcs.cockpit;
        const void* dtor = nullptr;
        bound = bind(c, context, "?binding_context@cockpit@@YAPEAVccCockpitContext@1@XZ")
             && bind(c, device, "?get_wide_device@ccCockpitContext@cockpit@@QEAAPEAVavDevice@2@I@Z")
             && bind(c, scan, "?update@avMLWS@cockpit@@UEAAXXZ") && bind(c, forget, "?ClearThreats@avMLWS@cockpit@@IEAAXXZ")
             && bind(c, slotCtor, "??0MWS_Threat@cockpit@@QEAA@XZ") && bind(c, slotDtor, "??1MWS_Threat@cockpit@@QEAA@XZ")
             && bind(c, contacts, "?get_contacts@avMLWS@cockpit@@QEBAAEBV?$map@IVMLWS_contact@cockpit@@U?$less@I@std@@V?$allocator@U?$pair@$$CBIVMLWS_contact@cockpit@@@std@@@ed@@@std@@XZ")
             && bind(c, bearing, "?get_spike_world@avMLWS@cockpit@@IEAA?AVPolar@Math@@AEAVMLWS_contact@2@@Z")
             && bind(c, table, "??_7avMLWS@cockpit@@6BccContextRelatedObject@1@@")
             && at(c, kContactTable, dtor) && dtor == reinterpret_cast<const char*>(c) + kContactDtor;
        return bound;
    }
    // The class expects its aircraft module to size the list of warning slots; as a plain device it is empty.
    bool prepare(char* dev) {
        char *b = nullptr, *e = nullptr, *cap = nullptr;
        constexpr std::size_t n = 16, size = 72;
        if (!at(dev, 352, b) || !at(dev, 360, e) || !at(dev, 368, cap)) return false;
        if (b) return e == b + n * size && cap == e;
        if (e || cap) return false;
        b = static_cast<char*>(dcs.alloc(n * size));
        if (!b) return false;
        for (std::size_t i = 0; i < n; ++i) slotCtor(b + i * size);
        e = b + n * size;
        std::memcpy(dev + 352, &b, 8); std::memcpy(dev + 360, &e, 8); std::memcpy(dev + 368, &e, 8);
        unsigned active = 0; unsigned short limit = n;
        std::memcpy(dev + 376, &active, 4); std::memcpy(dev + 384, &limit, 2);
        return true;
    }
    // Contacts sit in a std::map<id, contact>: node links +0 / +8 / +16, end marker +25, id +32, contact +40.
    bool collect(char* dev, double now) {
        const char* map = static_cast<const char*>(contacts(dev));
        const char *head = nullptr, *node = nullptr; std::size_t count = 0;
        if (map != dev + 208 || !at(map, 0, head) || !at(map, 8, count) || count > 512 || !at(head, 8, node)) return false;
        std::vector<const char*> todo{node};
        std::size_t visited = 0;
        while (!todo.empty()) {
            node = todo.back(); todo.pop_back();
            if (node == head) continue;
            if (++visited > count || !readable(node, 136) || node[25]) return false;
            const char *left, *right, *link; const void* tab; unsigned id, hits; double seen;
            std::memcpy(&left, node, 8); std::memcpy(&right, node + 16, 8); std::memcpy(&id, node + 32, 4);
            std::memcpy(&tab, node + 40, 8); std::memcpy(&link, node + 88, 8); std::memcpy(&seen, node + 96, 8);
            std::memcpy(&hits, node + 128, 4);
            todo.push_back(left); todo.push_back(right);
            if (tab != reinterpret_cast<const char*>(dcs.cockpit) + kContactTable) return false;
            if (!id || !link || hits <= 3 || !(now - seen <= 0.5) || !readable(link - 256, 8)) continue;
            Polar p{};
            bearing(dev, &p, const_cast<char*>(node) + 40);
            if (!(p.range > 1 && p.range < 150000) || !(std::fabs(p.az) < 3.2) || !(std::fabs(p.el) < 1.6)) continue;
            filter.feed(id, seen, ray(p.az, p.el) * p.range);
        }
        return visited == count;
    }
    void run(double now) {
        if (now < last) { filter.clear(); last = -1; }
        if (now - last < 0.05) return;
        last = now;
        if (!resolve()) { state = WRONG_BUILD; return; }
        void* ctx = context();
        char* dev = ctx ? static_cast<char*>(device(ctx, (unsigned)mws_dev.get())) : nullptr;
        const void* tab = nullptr;
        if (!dev || !readable(dev, 1176) || !at(dev, 0, tab) || tab != table) { state = WAITING; return; }
        char *eyes = nullptr, *eyes_end = nullptr;
        std::memcpy(&eyes, dev + 184, 8); std::memcpy(&eyes_end, dev + 192, 8);
        if (eyes == eyes_end || dev[225] || !prepare(dev)) { state = FAILED; return; }   // +225: flag that sees through everything
        scan(dev);
        state = collect(dev, now) ? RUNNING : FAILED;
        filter.expire(now);
        was_on = true;
    }
    void stop() {
        if (was_on && dcs.good()) {
            void* ctx = context(); char* dev = ctx ? static_cast<char*>(device(ctx, (unsigned)mws_dev.get())) : nullptr;
            const void* tab = nullptr;
            if (dev && at(dev, 0, tab) && tab == table) forget(dev);
        }
        was_on = false; filter.clear();
    }
    void publish(const Own& own) {
        static Out out("MWS_T", 8, {"VIS", "REL", "EL", "TGO"});
        std::vector<const MissileFilter::Track*> t;
        for (auto& k : filter.tracks()) if (k.second.threat) t.push_back(&k.second);
        std::sort(t.begin(), t.end(), [](auto* a, auto* b) { return a->tgo < b->tgo; });
        for (std::size_t i = 0; i < out.rows(); ++i) {
            if (i >= t.size()) { out.hide(i); continue; }
            const Dir& p = t[i]->pos;
            out.set(i, {1, wrap(std::atan2(p.z, p.x) - heading(own)), std::atan2(p.y, std::hypot(p.x, p.z)), t[i]->tgo});
        }
        mws_n.set((double)t.size()); mws_seen.set((double)filter.tracks().size());
    }
} mws;

// ------------------------------------------------------------------ data link
Param dl_on("NAT_DL"), dl_state("NAT_DL_STATE"), dl_n("NAT_DL_N"), dl_rx("NAT_DL_RX");
struct Link {
    using Obj = void*;
    void *(*termCtor)(Obj, Obj, unsigned, unsigned, Obj, unsigned, Obj) = nullptr, *(*radioCtor)(Obj, bool) = nullptr,
         *(*statusCtor)(Obj, unsigned, Obj) = nullptr, *(*queue)(Obj) = nullptr, *(*communicator)(Obj) = nullptr;
    Fn termDtor = nullptr, radioDtor = nullptr, linkCtor = nullptr, radioUpdate = nullptr;
    void (*linkSet)(Obj, Obj) = nullptr, (*setBody)(Obj, Obj) = nullptr, (*setDevices)(Obj, double, double) = nullptr,
         (*setFrequency)(Obj, double) = nullptr, (*setBandwidth)(Obj, double) = nullptr, (*setModulation)(Obj, int) = nullptr,
         (*setSelectivity)(Obj, bool, bool) = nullptr, (*setReceiver)(Obj, bool) = nullptr, (*setTransmitter)(Obj, bool) = nullptr,
         (*setReceivers)(Obj, const unsigned&) = nullptr, (*setDefaults)(Obj, const unsigned&) = nullptr, (*send)(Obj, const void*) = nullptr;
    int (*coalition)(const void*) = nullptr;
    bool (*parse)(const Text&) = nullptr;
    int (*element)(int) = nullptr, (*unpackMember)(void*) = nullptr, (*unpackTrack)(void*) = nullptr, (*unpackText)(Text*) = nullptr,
        (*extension)(const Text&, Text&) = nullptr, (*packMember)(const void*, Text&) = nullptr;
    void (*fighterTrack)(const Text&, void*) = nullptr, (*toMap)(double, double, Dir&) = nullptr, (*toLatLon)(double, double, double&, double&) = nullptr;
    void* (*find)(unsigned) = nullptr;
    void*** contexts = nullptr;

    alignas(16) char term[0x400], radio[0x400], status[64];     // needs 0x340, 0x2b8, 40
    void *owner = nullptr, *iface = nullptr;
    unsigned own_id = 0;
    int state = OFF, rx_bits = -1; bool bound = false, alive = false;
    double last = -1, last_tx = -1;
    unsigned long received = 0;
    LinkPicture picture;

    bool resolve() {
        if (bound) return true;
        HMODULE r = dcs.radio, g = dcs.general, c = dcs.cockpit, e = dcs.core;
        const char* f = reinterpret_cast<const char*>(c) + kFindObject;
        bound = bind(r, termCtor, "??0wDatalinkCommunicator@@QEAA@V?$cPointerTemplate@VMovingObject@@@@IIPEAVIwTransiver@@W4DatalinkTypes@@PEAVNetSendTransiverStatus@0@@Z")
             && bind(r, termDtor, "??1wDatalinkCommunicator@@UEAA@XZ") && bind(r, radioCtor, "??0wTransiverOwner@@QEAA@_N@Z")
             && bind(r, radioDtor, "??1wTransiverOwner@@UEAA@XZ")
             && bind(r, statusCtor, "??0DlinkNetSendTransiverStatusCmn@@QEAA@W4DatalinkTypes@@V?$cPointerTemplate@VMovingObject@@@@@Z")
             && bind(r, queue, "?get_msgs_gueue@wDatalinkCommunicator@@UEAAAEAV?$list@Udatalink_msg@@V?$allocator@Udatalink_msg@@@ed@@@ed@@XZ")
             && bind(r, communicator, "?getCommunicator@wDatalinkCommunicator@@UEAAAEAVwCommunicator@@XZ")
             && bind(r, setReceivers, "?setEnabledReceiverBits@wDatalinkCommunicator@@UEAAXAEBV?$bitset@$0CA@@std@@@Z")
             && bind(r, setDefaults, "?setDefaultTransceiversBits@wCommunicator@@UEAAXAEBV?$bitset@$0CA@@std@@@Z")
             && bind(r, send, "?send_msg@wDatalinkCommunicator@@UEAAXAEBUdatalink_msg@@@Z")
             && bind(r, setBody, "?setBody@wTransiver@@UEAAXPEAVviObject@@@Z") && bind(r, setDevices, "?setDevices@wTransiver@@UEAAXNN@Z")
             && bind(r, setFrequency, "?setExactFrequency@wTransiver@@UEAAXN@Z") && bind(r, setBandwidth, "?setBandWidth@wTransiver@@UEAAXN@Z")
             && bind(r, setModulation, "?setModulation@wTransiver@@UEAAXW4wModulation@@@Z")
             && bind(r, setSelectivity, "?setUseFrequencySelectivity@wTransiver@@UEAAX_N0@Z")
             && bind(r, setReceiver, "?setReceiverOnOff@wTransiver@@UEAAX_N@Z") && bind(r, setTransmitter, "?setTransmitterOnOff@wTransiver@@UEAAX_N@Z")
             && bind(r, radioUpdate, "?update@wTransiver@@UEAAXXZ")
             && bind(r, parse, "?parse@msgParser@TADIL_J@@SA_NAEBV?$basic_string@D@ed@@@Z")
             && bind(r, element, "?getInt@msgParser@TADIL_J@@SA?BHW4DataElement@2@@Z")
             && bind(r, unpackMember, "?unpackAirPPLI@msgPacker@TADIL_J@@SAHAEAUDataAirPPLI@2@@Z")
             && bind(r, unpackTrack, "?unpackAirTrack@msgPacker@TADIL_J@@SAHAEAUDataAirTrack@2@@Z")
             && bind(r, unpackText, "?unpackFreeText@msgPacker@TADIL_J@@SAHAEAV?$basic_string@D@ed@@@Z")
             && bind(r, extension, "?parseExtensionMessage@TADIL_J@@YA?AW4ExtensionMessage@1@AEBV?$basic_string@D@ed@@AEAV34@@Z")
             && bind(r, fighterTrack, "?extract_FighterToFighterAirTrack@TADIL_J@@YAXAEBV?$basic_string@D@ed@@AEAUDataAirTrack@1@@Z")
             && bind(r, packMember, "?packAirPPLI@msgPacker@TADIL_J@@SAHAEBUDataAirPPLI@2@AEAV?$basic_string@D@ed@@@Z")
             && bind(e, linkCtor, "??0LinkBase@@QEAA@XZ") && bind(e, linkSet, "?Set@LinkBase@@IEAAXPEAVLinkHost@@@Z")
             && bind(g, coalition, "?Coalition@MovingObject@@QEBA?BW4wcCoalitionName@@XZ")
             && bind(g, toMap, "?GetCoords@MapCoords@MapCoordsSpace@@SAXNNAEAVVec3d@osg@@@Z")
             && bind(g, toLatLon, "?LatLon@MapCoords@MapCoordsSpace@@SAXNNAEAN0@Z")
             && bind(c, contexts, "?contexts_ptr@ccCockpitContext@cockpit@@0PAPEAV12@A");
        find = reinterpret_cast<void* (*)(unsigned)>(const_cast<char*>(f));
        return bound;
    }
    void* cockpitInterface() { void** a = nullptr; void* i = nullptr; return read(contexts, a) && read(a + 2, i) ? i : nullptr; }
    using Register = void (*)(void*, unsigned char, void*);

    bool start(void* me) {
        iface = cockpitInterface();
        auto reg = iface ? slot<Register>(iface, 37) : nullptr;
        own_id = objectId(me);
        if (!reg || !own_id) return false;
        std::memset(term, 0, sizeof term); std::memset(radio, 0, sizeof radio); std::memset(status, 0, sizeof status);
        alignas(8) char link[24] = {};                          // a pointer to us; the callee takes it over
        linkCtor(link); linkSet(link, static_cast<char*>(me) + 256);
        statusCtor(status, 2, link);
        radioCtor(radio, false);
        setBody(radio, me); setDevices(radio, 2.5e-6, 100.0);
        setFrequency(radio, 1092500000.0); setBandwidth(radio, 3000000.0); setModulation(radio, 0); setSelectivity(radio, false, false);
        std::memset(link, 0, sizeof link);
        linkCtor(link); linkSet(link, static_cast<char*>(me) + 256);
        termCtor(term, link, 0x400, 0x400, radio, 2, status);
        reg(iface, 2, term);
        owner = me; alive = true; rx_bits = -1; last_tx = -1;
        return true;
    }
    void stop() {
        picture.clear();
        if (!alive) return;
        alive = false;
        setReceiver(radio, false); setTransmitter(radio, false);
        if (cockpitInterface() == iface) if (auto reg = slot<Register>(iface, 37)) reg(iface, 2, nullptr);
        termDtor(term); radioDtor(radio);
        if (auto del = slot<void* (*)(void*, unsigned)>(status, 0)) del(status, 0);      // destroy, do not free
        owner = iface = nullptr;
    }
    void freeText(Text& t) { if (t.capacity > 15) { dcs.release(const_cast<char*>(t.ptr)); t.capacity = 15; t.size = 0; } }

    // One message: 160 bytes, sender id first, the coded text at +120.
    void message(const char* m, double now) {
        unsigned sender; Text text;
        std::memcpy(&sender, m, 4); std::memcpy(static_cast<void*>(&text), m + 120, 32);
        if (!sender || sender == own_id || !m[117] || !text.size || text.size > 16384 || !readable(text.data(), text.size)) return;
        void* peer = find(sender);
        if (!readable(peer, 640) || coalition(peer) != coalition(owner)) return;      // the other side's net is encrypted
        if (!parse(text)) return;
        int kind = element(1);
        alignas(16) char d[96] = {};
        if (kind == 16) { if (!unpackMember(d)) return; }                              // a participant's own position
        else if (kind == 23) { if (!unpackTrack(d)) return; }                          // an air track
        else if (kind == 91) {                                                         // fighter to fighter track as free text
            Text free, body; bool ok = unpackText(&free) && extension(free, body) == 0 && body.size && body.size < 1024 && numbers(body);
            if (ok) fighterTrack(body, d);
            freeText(free); freeText(body);
            if (!ok) return;
        } else return;
        double v[5]; unsigned about;                      // altitude ft, latitude, longitude, course deg, speed kt
        std::memcpy(v, d, sizeof v); std::memcpy(&about, d + 40, 4);
        if (!(std::fabs(v[0]) < 2e5 && std::fabs(v[1]) <= 90 && std::fabs(v[2]) <= 180 && v[4] >= 0 && v[4] < 3000)) return;
        LinkTrack k;
        k.member = kind == 16; k.id = k.member ? sender : about; k.sender = sender; k.t = now;
        if (!k.id || k.id == own_id) return;
        toMap(v[1], v[2], k.pos); k.pos.y = v[0] * 0.3048;
        double a = v[3] * 0.0174532925199433, s = v[4] * 0.514444444;
        k.vel = {std::cos(a) * s, 0, std::sin(a) * s};
        if (k.member) k.side = 1;
        else if (void* o = find(k.id)) { if (readable(o, 640)) { int x = coalition(o); k.side = x == coalition(owner) ? 1 : (x == 1 || x == 2 ? 2 : 0); } }
        picture.add(k); ++received;
    }
    static bool numbers(const Text& t) {                  // eleven numbers separated by commas, or DCS's reader misbehaves
        if (!readable(t.data(), t.size)) return false;
        std::istringstream in(std::string(t.data(), t.size)); double x; char c;
        for (int i = 0; i < 11; ++i) { if (!(in >> x)) return false; if (i < 10 && (!(in >> c) || c != ',')) return false; }
        return true;
    }
    void drain(double now) {                              // std::list of messages; each is ours to delete
        struct List { char* head; std::size_t count; }* l = static_cast<List*>(queue(term));
        if (!readable(l, sizeof *l) || !readable(l->head, 16)) return;
        for (int budget = 100; budget-- && l->count;) {
            char *n, *next, *prev;
            std::memcpy(&n, l->head, 8);
            if (n == l->head || !readable(n, 176)) return;
            message(n + 16, now);
            std::memcpy(&next, n, 8); std::memcpy(&prev, n + 8, 8);
            std::memcpy(prev, &next, 8); std::memcpy(next + 8, &prev, 8); --l->count;
            Text t; std::memcpy(static_cast<void*>(&t), n + 136, 32); freeText(t); t.capacity = 15;
            dcs.release(n);
        }
    }
    void transmit(const Own& o, double now) {             // our own position, once a second
        if (now - last_tx < 1.0) return;
        last_tx = now;
        struct { double alt, lat, lon, course, speed; unsigned id, pad; std::uint64_t name_len; char name[8]; char number, p1[7];
                 std::uint64_t f1; bool f2; char p2[7]; std::uint64_t track; } r{};
        static_assert(sizeof r == 96, "position report layout");
        toLatLon(o.pos.x, o.pos.z, r.lat, r.lon);
        r.alt = o.pos.y / 0.3048; r.speed = std::hypot(o.vel.x, o.vel.z) / 0.514444444;
        r.course = std::fmod(std::atan2(o.vel.z, o.vel.x) * 57.2957795 + 360, 360);
        r.id = own_id; r.track = own_id; r.name_len = 4; std::memcpy(r.name, "SU57", 4); r.number = 1;
        Text t;
        if (packMember(&r, t) == 1) {
            alignas(16) char m[160] = {};
            std::memcpy(m, &own_id, 4); m[117] = 1; std::memcpy(m + 120, static_cast<void*>(&t), 32);
            send(term, m);
        }
        freeText(t);
    }
    void run(const Own& o, double now, int want) {
        if (now < last) { picture.clear(); last = -1; }
        if (now - last < 0.1) return;
        last = now;
        if (!resolve()) { state = WRONG_BUILD; return; }
        void* me = dcs.ownObject();
        if (!me || !readable(me, 640)) { state = WAITING; return; }
        if (alive && (me != owner || objectId(me) != own_id)) stop();
        if (!alive && !start(me)) { state = WAITING; return; }
        setReceiver(radio, true);
        radioUpdate(radio);
        drain(now);
        setTransmitter(radio, want > 1);
        if (rx_bits != 1) { unsigned bits = 1; setReceivers(term, bits); setDefaults(communicator(term), bits); rx_bits = 1; }
        if (want > 1) transmit(o, now);
        state = RUNNING;
    }
    void publish(const Own& o, double now) {
        static Out out("DL_T", 24, {"VIS", "N", "E", "ALT", "HDG", "SPD", "IFF", "MEMBER", "ID"});
        auto t = picture.now(now, o.pos);
        for (std::size_t i = 0; i < out.rows(); ++i) {
            if (i >= t.size()) { out.hide(i); continue; }
            const LinkTrack& k = t[i];
            out.set(i, {1, k.pos.x, k.pos.z, k.pos.y, std::atan2(k.vel.z, k.vel.x), std::hypot(k.vel.x, k.vel.z), (double)k.side, k.member ? 1.0 : 0.0, (double)k.id});
        }
        dl_n.set((double)t.size()); dl_rx.set((double)received);
    }
} dlink;

// ------------------------------------------------------------------ IRST
Param ir_on("NAT_IRST"), ir_state("NAT_IRST_STATE"), ir_n("NAT_IRST_N");
void (*pointOf)(void*, Dir*) = nullptr;                              // MovingObject::GetPoint / VectorVelocity
const float* (*velocityOf)(const void*) = nullptr;
Dir ir_eye;                                                          // where our sensor sits, for the aspect below
float irRange(void*, void* target) {                                 // replaces a function the base class leaves empty
    Dir p; pointOf(target, &p);
    const float* v = velocityOf(target);
    Dir los = p - ir_eye; double s = v ? std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) : 0;
    return (float)irstRange(s > 30 ? (los.x * v[0] + los.y * v[1] + los.z * v[2]) / (s * std::max(1.0, len(los))) : 0);
}
struct Irst {
    struct Pose { double m[16]; };                                   // forward, up, right, position: 4 numbers each
    Fn ctor = nullptr, dtor = nullptr, init = nullptr, refresh = nullptr, search = nullptr;
    void (*power)(void*, bool) = nullptr, (*carrier)(void*, void*) = nullptr, (*mount)(void*, const Pose&) = nullptr, (*aperture)(void*, float) = nullptr;
    alignas(16) char sensor[1100]; void* table[32];
    int state = OFF; bool bound = false, alive = false; double last = -1; unsigned step = 0;
    BearingMemory memory;

    bool resolve() {
        if (bound) return true;
        HMODULE c = dcs.cockpit;
        bound = bind(c, ctor, "??0avIRSensor@cockpit@@QEAA@XZ")
             && bind(c, dtor, "??1avIRSensor@cockpit@@UEAA@XZ") && bind(c, init, "?initialize@avIRSensor@cockpit@@UEAAXXZ")
             && bind(c, refresh, "?update_platform_position@avPlatform@cockpit@@QEAAXXZ") && bind(c, search, "?search@avIRSensor@cockpit@@MEAAXXZ")
             && bind(c, power, "?setElecPower@avIRSensor@cockpit@@UEAAX_N@Z") && bind(c, carrier, "?set_carrier@avPlatform@cockpit@@UEAAXPEAVMovingObject@@@Z")
             && bind(c, mount, "?setPlatformInitialLocalPosition@avPlatform@cockpit@@UEAAXAEBV?$wPosition3@N@@@Z")
             && bind(c, aperture, "?setHalfApertureSize@avIRSensor@cockpit@@QEAAXM@Z")
             && bind(dcs.general, pointOf, "?GetPoint@MovingObject@@UEAA?AVVec3d@osg@@XZ")
             && bind(dcs.general, velocityOf, "?VectorVelocity@MovingObject@@UEBAAEBVVec3f@osg@@XZ");
        return bound;
    }
    bool start() {
        std::memset(sensor, 0, sizeof sensor);
        ctor(sensor);
        void** t = nullptr;
        if (!read(sensor, t) || !readable(t - 1, sizeof table)) return false;
        std::memcpy(table, t - 1, sizeof table);                     // type information + 31 functions
        table[20] = reinterpret_cast<void*>(&irRange);               // function 19: detection range against a target
        void** own = table + 1; std::memcpy(sensor, &own, 8);
        alive = true;
        init(sensor);
        return true;
    }
    void stop() {
        memory.clear();
        if (!alive) return;
        alive = false;
        power(sensor + 560, false); dtor(sensor);
    }
    void run(const Own& o, double now) {
        if (now < last) { memory.clear(); last = -1; }
        if (now - last < 0.099) return;
        last = now;
        if (!resolve()) { state = WRONG_BUILD; return; }
        void* me = dcs.ownObject();
        if (!me || !readable(me, 640)) { state = WAITING; return; }
        if (!alive && !start()) { state = FAILED; return; }
        double az, el; scanStep(step++, az, el);
        Dir f = ray(az, el), u{-std::sin(el) * std::cos(az), std::cos(el), -std::sin(el) * std::sin(az)}, r{-std::sin(az), 0, std::cos(az)};
        ir_eye = o.pos + toWorld(o.body, {7.9, 0.95, 0.3});            // the ball in front of the windscreen, right of centre
        Pose p{{f.x, f.y, f.z, 0, u.x, u.y, u.z, 0, r.x, r.y, r.z, 0, 7.9, 0.95, 0.3, 1}};
        carrier(sensor, me); mount(sensor, p); power(sensor + 560, true);
        aperture(sensor, 0.279f);                                    // 16 deg
        refresh(sensor);
        search(sensor);
        char *b = nullptr, *e = nullptr;                             // result list: 24 bytes each, object link at +16
        std::memcpy(&b, sensor + 984, 8); std::memcpy(&e, sensor + 992, 8);
        if (e < b || (e - b) % 24 || e - b > 4096 * 24 || (e != b && !readable(b, e - b))) { state = FAILED; return; }
        for (; b != e; b += 24) {
            char* link; std::memcpy(&link, b + 16, 8);
            if (!link || !readable(link - 256, 640) || link - 256 == me) continue;
            Dir q; pointOf(link - 256, &q);
            Dir los = q - ir_eye; double d = len(los);
            if (unsigned id = objectId(link - 256)) if (d > 100 && d < 200000) memory.see(id, now, los * (1 / d));
        }
        state = RUNNING;
    }
    void publish(const Own& o, double now) {
        static Out out("IRST_T", 16, {"VIS", "AZ", "EL", "NUM"});
        memory.project(now, o.body);
        std::size_t i = 0;
        for (auto& k : memory.tracks()) if (i < out.rows()) out.set(i++, {1, k.second.az, k.second.el, (double)k.second.number});
        ir_n.set((double)i);
        for (; i < out.rows(); ++i) out.hide(i);
    }
} irst;

bool mws_dead = false, dl_dead = false, ir_dead = false;             // faulted once: off until DCS restarts
} // namespace

void update(const Own& own) {
    double want_mws = mws_on.get(), want_dl = dl_on.get(), want_ir = ir_on.get();
    static bool idle = true;
    if (want_mws < 0.5 && want_dl < 0.5 && want_ir < 0.5) {
        if (!idle) release();
        idle = true;
        return;
    }
    idle = false;
    if (!dcs.good()) {
        double s = dcs.state == 2 ? WRONG_BUILD : WAITING, off = OFF;
        mws_state.set(want_mws > 0.5 ? s : off); dl_state.set(want_dl > 0.5 ? s : off); ir_state.set(want_ir > 0.5 ? s : off);
        return;
    }
    double now = dcs.clock();
    auto feature = [&](bool want, bool& dead, auto& unit, Param& st, auto run) {
        if (!dead && !guarded([&] { if (want) run(); else { unit.stop(); unit.state = OFF; } })) dead = true;
        if (dead) unit.state = FAILED;
        st.set(want || dead ? unit.state : OFF);
    };
    feature(want_mws > 0.5, mws_dead, mws, mws_state, [&] { mws.run(now); });
    feature(want_dl > 0.5, dl_dead, dlink, dl_state, [&] { dlink.run(own, now, (int)want_dl); });
    feature(want_ir > 0.5, ir_dead, irst, ir_state, [&] { irst.run(own, now); });
    static double shown = -1;
    if (now < shown || now - shown >= 0.05) {
        shown = now;
        if (mws_dead) mws.filter.clear();
        if (dl_dead) dlink.picture.clear();
        if (ir_dead) irst.memory.clear();
        mws.publish(own); dlink.publish(own, now); irst.publish(own, now);
    }
}

void release() {
    if (!dcs.good()) return;
    if (!mws_dead && !guarded([] { mws.stop(); })) mws_dead = true;
    if (!dl_dead && !guarded([] { dlink.stop(); })) dl_dead = true;
    if (!ir_dead && !guarded([] { irst.stop(); })) ir_dead = true;
    mws.last = dlink.last = irst.last = -1;
    mws_state.set(OFF); dl_state.set(OFF); ir_state.set(OFF);
}

}} // namespace su57::native
