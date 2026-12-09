<!-- part of the murmur merged skill 'doc-writer' (cluster OC6); extracted verbatim from the merged body for on-demand loading -->

## Format-Specific Guidelines

### Markdown (README, guides)
- Use headings for navigation (`##` for sections, `###` for subsections)
- Keep paragraphs short (3-5 sentences max)
- Use code blocks with language tags for all code examples
- Use tables for parameter/option documentation
- Include a table of contents for documents longer than 3 sections

### JSDoc
```javascript
/**
 * Brief description of what the function does.
 *
 * @param {string} name - Description of the parameter
 * @param {Object} [options] - Optional configuration
 * @param {number} [options.timeout=3000] - Timeout in milliseconds
 * @returns {Promise<Result>} Description of return value
 * @throws {ValidationError} When name is empty
 *
 * @example
 * const result = await fetchUser("alice", { timeout: 5000 });
 */
```

### Python Docstrings (Google Style)
```python
def fetch_user(name: str, timeout: int = 3000) -> User:
    """Fetch a user by name from the remote API.

    Args:
        name: The username to look up. Must be non-empty.
        timeout: Request timeout in milliseconds. Defaults to 3000.

    Returns:
        The matching User object.

    Raises:
        ValidationError: If name is empty.
        TimeoutError: If the request exceeds the timeout.

    Example:
        >>> user = fetch_user("alice", timeout=5000)
        >>> user.name
        'alice'
    """
```

### reStructuredText
```rst
.. function:: fetch_user(name, timeout=3000)

   Fetch a user by name from the remote API.

   :param str name: The username to look up. Must be non-empty.
   :param int timeout: Request timeout in milliseconds.
   :returns: The matching User object.
   :rtype: User
   :raises ValidationError: If name is empty.
```
