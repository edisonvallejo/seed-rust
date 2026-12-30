// @req REQ-001
/// Fixed-capacity FIFO circular buffer (zero heap allocation).
#[derive(Debug)]
pub struct RingBuffer<T, const CAPACITY: usize> {
    storage: [Option<T>; CAPACITY],
    head: usize,
    tail: usize,
    len: usize,
}

impl<T, const CAPACITY: usize> Default for RingBuffer<T, CAPACITY> {
    fn default() -> Self {
        Self::new()
    }
}

impl<T, const CAPACITY: usize> RingBuffer<T, CAPACITY> {
    // @req REQ-001
    /// Creates an empty buffer (`CAPACITY` must be greater than `0`).
    ///
    /// ```compile_fail
    /// use seed_core::RingBuffer;
    /// let _buf = RingBuffer::<i32, 0>::new();
    /// ```
    #[must_use]
    pub fn new() -> Self {
        const {
            assert!(CAPACITY > 0, "RingBuffer capacity must be greater than 0");
        }
        Self {
            storage: core::array::from_fn(|_| None),
            head: 0,
            tail: 0,
            len: 0,
        }
    }

    // @req REQ-001, REQ-002
    pub fn push(&mut self, value: T) -> Result<(), T> {
        if self.is_full() {
            return Err(value);
        }
        self.storage[self.tail] = Some(value);
        self.tail = (self.tail + 1) % CAPACITY;
        self.len += 1;
        Ok(())
    }

    // @req REQ-001, REQ-003
    pub fn pop(&mut self) -> Option<T> {
        if self.is_empty() {
            return None;
        }
        let item = self.storage[self.head].take();
        self.head = (self.head + 1) % CAPACITY;
        self.len -= 1;
        item
    }

    #[must_use]
    pub fn len(&self) -> usize {
        self.len
    }

    #[must_use]
    pub const fn capacity(&self) -> usize {
        CAPACITY
    }

    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.len == 0
    }

    #[must_use]
    pub fn is_full(&self) -> bool {
        self.len == CAPACITY
    }
}

#[cfg(test)]
mod tests {
    use super::RingBuffer;

    // @verifies REQ-001
    #[test]
    fn preserves_fifo_order_and_wrap_around() {
        let mut buffer = RingBuffer::<i32, 3>::new();
        assert_eq!(buffer.capacity(), 3);
        assert!(buffer.is_empty());
        assert!(!buffer.is_full());

        assert_eq!(buffer.push(10), Ok(()));
        assert_eq!(buffer.push(20), Ok(()));
        assert_eq!(buffer.push(30), Ok(()));
        assert_eq!(buffer.len(), 3);
        assert!(buffer.is_full());

        assert_eq!(buffer.pop(), Some(10));
        assert_eq!(buffer.pop(), Some(20));
        assert_eq!(buffer.len(), 1);

        assert_eq!(buffer.push(40), Ok(()));
        assert_eq!(buffer.push(50), Ok(()));
        assert_eq!(buffer.len(), 3);

        assert_eq!(buffer.pop(), Some(30));
        assert_eq!(buffer.pop(), Some(40));
        assert_eq!(buffer.pop(), Some(50));
        assert!(buffer.is_empty());
    }

    // @verifies REQ-002
    #[test]
    fn rejects_push_when_full_without_data_loss() {
        let mut buffer = RingBuffer::<i32, 2>::new();
        assert_eq!(buffer.push(1), Ok(()));
        assert_eq!(buffer.push(2), Ok(()));
        assert_eq!(buffer.push(3), Err(3));
        assert_eq!(buffer.len(), 2);

        assert_eq!(buffer.pop(), Some(1));
        assert_eq!(buffer.pop(), Some(2));
    }

    // @verifies REQ-003
    #[test]
    fn pop_on_empty_returns_none_safely() {
        let mut buffer = RingBuffer::<i32, 2>::new();
        assert_eq!(buffer.pop(), None);

        assert_eq!(buffer.push(42), Ok(()));
        assert_eq!(buffer.pop(), Some(42));
        assert_eq!(buffer.pop(), None);

        assert_eq!(buffer.push(7), Ok(()));
        assert_eq!(buffer.pop(), Some(7));
    }
}
