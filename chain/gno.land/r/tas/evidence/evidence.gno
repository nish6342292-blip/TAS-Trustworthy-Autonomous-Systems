package evidence

import (
    "chain/runtime/unsafe"
    "encoding/hex"
    "sort"
)

type EvidenceRecord struct {
    EvidenceID string
    Fingerprint string
    RegisteredBy address
}

var records = map[string]EvidenceRecord{}

func Register(cur realm, evidenceID string, fingerprint string) {
    if !cur.Previous().IsUserCall() {
        panic("user transaction required")
    }
    if evidenceID == "" {
        panic("evidence ID cannot be empty")
    }
    if len(fingerprint) != 64 {
        panic("fingerprint must be a 64-character SHA-256 hash")
    }

    decoded, err := hex.DecodeString(fingerprint)
    if err != nil || len(decoded) != 32 {
        panic("fingerprint must contain valid hexadecimal characters")
    }

    if records[evidenceID].EvidenceID != "" {
        panic("evidence ID already registered")
    }

    records[evidenceID] = EvidenceRecord{
        EvidenceID: evidenceID,
        Fingerprint: hex.EncodeToString(decoded),
        RegisteredBy: unsafe.OriginCaller(),
    }
}

func Get(evidenceID string) EvidenceRecord {
    return records[evidenceID]
}

func Exists(evidenceID string) bool {
    return records[evidenceID].EvidenceID != ""
}

func Count() int {
    return len(records)
}

func Render(path string) string {
    if path == "" {
        return "TAS Evidence Registry"
    }
    return "TAS Evidence Registry: " + path
}



func List() []EvidenceRecord {
    ids := make([]string, 0, len(records))

    for id := range records {
        ids = append(ids, id)
    }

    sort.Strings(ids)

    result := make([]EvidenceRecord, 0, len(ids))

    for _, id := range ids {
        result = append(result, records[id])
    }

    return result
}

func ListPage(offset int, limit int) []EvidenceRecord {
    if offset < 0 || limit <= 0 {
        return []EvidenceRecord{}
    }

    all := List()

    if offset >= len(all) {
        return []EvidenceRecord{}
    }

    end := offset + limit
    if end > len(all) {
        end = len(all)
    }

    result := make([]EvidenceRecord, 0, end-offset)

    for i := offset; i < end; i++ {
        result = append(result, all[i])
    }

    return result
}

func IsRegisteredBy(evidenceID string, caller address) bool {
    record := records[evidenceID]

    if record.EvidenceID == "" {
        return false
    }

    return record.RegisteredBy == caller
}

func VerifyFingerprint(evidenceID string, fingerprint string) bool {
    record := records[evidenceID]

    if record.EvidenceID == "" {
        return false
    }

    decoded, err := hex.DecodeString(fingerprint)
    if err != nil || len(decoded) != 32 {
        return false
    }

    normalized := hex.EncodeToString(decoded)
    return record.Fingerprint == normalized
}

type RegistryStats struct {
    TotalRecords int
    Active bool
}

func RegistrySummary() RegistryStats {
    return RegistryStats{
        TotalRecords: Count(),
        Active: true,
    }
}


