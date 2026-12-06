pub fn checked_share(amount: u64, basis: u64) -> u64 {
    let product: u64 = amount * basis;
    product / 10000
}
pub fn decision(progress: u64, evidence: u64, partial: bool) -> bool {
    evidence > 0 && evidence <= 64 && progress > 0 && progress <= 10000 && (partial || progress == 10000)
}
pub fn signed_remainder(a: i64, b: i64) -> i64 {
    a % b
}
